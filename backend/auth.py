import hashlib
import os
import re
import secrets
import time
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, InvalidHashError, VerificationError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import select, delete, text
from sqlalchemy.orm import Session
from .database import Base, engine, get_db
from .models import Usuario, Sesion

router = APIRouter(prefix='/api/auth')
COOKIE = 'guarderia_session'
DURACION = 12 * 3600
MAX_INTENTOS = 5
BLOQUEO = 15 * 60
PH = PasswordHasher()
DUMMY = PH.hash(secrets.token_hex(32))

def produccion():
    return os.getenv('APP_ENV', '').lower() == 'production' or bool(os.getenv('VERCEL'))

def normalizar_usuario(value):
    return value.strip().lower()

def usuario_valido(value):
    return bool(re.fullmatch(r'[a-z0-9_.-]{3,40}', value))

def hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()

def crear_tablas():
    with engine.begin() as conn:
        Base.metadata.create_all(conn)
        if conn.dialect.name == 'postgresql':
            for tabla in ('usuarios', 'sesiones'):
                conn.execute(text(f'ALTER TABLE {tabla} ENABLE ROW LEVEL SECURITY'))

def verificar_password(hash_, password):
    try:
        return PH.verify(hash_, password)
    except (VerifyMismatchError, InvalidHashError, VerificationError):
        return False

def proteger_escritura(request: Request):
    # A cross-origin page cannot send this header without an allowed CORS preflight.
    if request.headers.get('X-Guarderia') != '1':
        raise HTTPException(403, 'Solicitud no autorizada')

def usuario_actual(request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get(COOKIE, '')
    if not token or len(token) > 128:
        raise HTTPException(401, 'Debes iniciar sesión')
    sesion = db.get(Sesion, hash_token(token))
    usuario = db.get(Usuario, sesion.usuario_id) if sesion and sesion.expira > int(time.time()) else None
    if not usuario or not usuario.activo or (produccion() and usuario.solo_prueba):
        raise HTTPException(401, 'Debes iniciar sesión')
    return usuario

def perfil(usuario):
    return {'id': usuario.id, 'username': usuario.username, 'nombre': usuario.nombre, 'rol': usuario.rol}

class Credenciales(BaseModel):
    username: str = Field(min_length=1, max_length=40)
    password: str = Field(min_length=1, max_length=256)

@router.post('/login', dependencies=[Depends(proteger_escritura)])
def login(datos: Credenciales, response: Response, db: Session = Depends(get_db)):
    username = normalizar_usuario(datos.username)
    usuario = db.scalar(select(Usuario).where(Usuario.username == username).with_for_update())
    ahora = int(time.time())
    if usuario and usuario.bloqueado_hasta > ahora:
        raise HTTPException(429, 'Demasiados intentos. Intenta nuevamente en 15 minutos.')
    valido = verificar_password(usuario.password_hash if usuario else DUMMY, datos.password)
    if not usuario or not usuario.activo or (produccion() and usuario.solo_prueba) or not valido:
        if usuario and usuario.activo:
            if usuario.bloqueado_hasta and usuario.bloqueado_hasta <= ahora:
                usuario.intentos = 0
                usuario.bloqueado_hasta = 0
            usuario.intentos += 1
            if usuario.intentos >= MAX_INTENTOS:
                usuario.bloqueado_hasta = ahora + BLOQUEO
            db.commit()
        raise HTTPException(401, 'Usuario o contraseña incorrectos')
    usuario.intentos = 0
    usuario.bloqueado_hasta = 0
    if PH.check_needs_rehash(usuario.password_hash):
        usuario.password_hash = PH.hash(datos.password)
    db.execute(delete(Sesion).where(Sesion.expira <= ahora))
    token = secrets.token_urlsafe(32)
    db.add(Sesion(token_hash=hash_token(token), usuario_id=usuario.id, expira=ahora+DURACION))
    db.commit()
    response.set_cookie(COOKIE, token, max_age=DURACION, httponly=True, secure=produccion(), samesite='strict', path='/')
    response.headers['Cache-Control'] = 'no-store'
    return perfil(usuario)

@router.get('/me')
def me(response: Response, usuario: Usuario = Depends(usuario_actual)):
    response.headers['Cache-Control'] = 'no-store'
    return perfil(usuario)

@router.post('/logout', dependencies=[Depends(proteger_escritura)])
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    token = request.cookies.get(COOKIE, '')
    if token and len(token) <= 128:
        db.execute(delete(Sesion).where(Sesion.token_hash == hash_token(token)))
        db.commit()
    response.delete_cookie(COOKIE, path='/', httponly=True, secure=produccion(), samesite='strict')
    return {'ok': True}
