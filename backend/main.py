from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from .database import get_db, ROOT
from .models import Lancha, Historial, Usuario, now
from .auth import router, usuario_actual, proteger_escritura, crear_tablas
from .schemas import LanchaDatos, LanchaSalida, HistorialSalida
from .auth import produccion

@asynccontextmanager
async def lifespan(app):
    if not produccion():
        crear_tablas()
    yield

app = FastAPI(title='Puerto Don Santiago | Guardería', version='0.1.1', lifespan=lifespan)

app.include_router(router)

@app.middleware('http')
async def no_cache_api(request, call_next):
    response = await call_next(request)
    if request.url.path.startswith('/api/'):
        response.headers['Cache-Control'] = 'no-store'
    return response

def buscar(id: int, db: Session):
    lancha = db.get(Lancha, id)
    if lancha is None:
        raise HTTPException(404, 'Embarcación no encontrada')
    return lancha

def guardar(db: Session, lancha: Lancha, accion: str, usuario: Usuario):
    try:
        db.flush()
        datos = LanchaDatos.model_validate(LanchaSalida.model_validate(lancha).model_dump()).model_dump(mode='json')
        datos['responsable'] = {'id': usuario.id, 'username': usuario.username, 'nombre': usuario.nombre}
        db.add(Historial(lancha_id=lancha.id, accion=accion, datos=datos))
        db.commit()
        db.refresh(lancha)
        return lancha
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, 'Ya existe una embarcación con esa patente o hay un conflicto de datos')

@app.get('/api/lanchas', response_model=list[LanchaSalida])
def listar(db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_actual)):
    return db.scalars(select(Lancha).order_by(Lancha.actualizado.desc(), Lancha.id.desc())).all()

@app.post('/api/lanchas', response_model=LanchaSalida, status_code=201, dependencies=[Depends(proteger_escritura)])
def crear(datos: LanchaDatos, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_actual)):
    lancha = Lancha(**datos.model_dump())
    db.add(lancha)
    return guardar(db, lancha, 'Registro', usuario)

@app.put('/api/lanchas/{id}', response_model=LanchaSalida, dependencies=[Depends(proteger_escritura)])
def editar(id: int, datos: LanchaDatos, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_actual)):
    lancha = buscar(id, db)
    for campo, valor in datos.model_dump().items():
        setattr(lancha, campo, valor)
    lancha.actualizado = now()
    return guardar(db, lancha, 'Actualización', usuario)

@app.get('/api/lanchas/{id}/historial', response_model=list[HistorialSalida])
def historial(id: int, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_actual)):
    buscar(id, db)
    return db.scalars(select(Historial).where(Historial.lancha_id == id).order_by(Historial.id.desc())).all()

app.mount('/', StaticFiles(directory=ROOT / 'frontend', html=True), name='frontend')
