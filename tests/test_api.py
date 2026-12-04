import os
from tempfile import TemporaryDirectory
from pathlib import Path

# Configurar una base aislada ANTES de importar la aplicación.
_temp = TemporaryDirectory()
os.environ['DATABASE_URL'] = f'sqlite:///{Path(_temp.name) / "test.db"}'
from fastapi.testclient import TestClient
from backend.main import app
from backend.database import engine, SessionLocal
from backend.auth import PH, COOKIE
from backend.models import Usuario, Sesion
from sqlalchemy import select

HEADERS = {"X-Guarderia": "1"}

def preparar_usuario():
    with SessionLocal() as db:
        if not db.scalar(select(Usuario).where(Usuario.username == "admin")):
            db.add(Usuario(username="admin", nombre="Administrador", password_hash=PH.hash("0000"), rol="admin", solo_prueba=True))
            db.commit()

def entrar(client):
    return client.post("/api/auth/login", json={"username":"Admin", "password":"0000"}, headers=HEADERS)

def test_flujo_completo():
    with TestClient(app, headers=HEADERS) as client:
        assert client.get('/').status_code == 200
        assert client.get('/css/styles.css').status_code == 200
        assert client.get('/js/app.js').status_code == 200
        assert client.get('/api/lanchas').status_code == 401
        preparar_usuario()
        assert entrar(client).status_code == 200
        assert client.get('/api/lanchas').json() == []
        datos = {'nombre':'Lancha de prueba','cliente':'Cliente ficticio','patente':'test-01','combustible':80,'carro':'Guardería','patente_carro':'CAR-01'}
        r = client.post('/api/lanchas', json=datos)
        assert r.status_code == 201, r.text
        assert r.json()['patente'] == 'TEST-01'
        id = r.json()['id']
        assert client.post('/api/lanchas', json=datos).status_code == 409
        assert client.post('/api/lanchas', json={**datos,'patente':'TEST-02','combustible':101}).status_code == 422
        assert client.post('/api/lanchas', json={**datos,'patente':'TEST-02','carro':'Sin carro'}).status_code == 422
        assert client.put(f'/api/lanchas/{id}', json={**datos,'combustible':50}).status_code == 200
        assert client.get('/api/lanchas').json()[0]['combustible'] == 50
        registros = client.get(f'/api/lanchas/{id}/historial').json()
        assert [r['datos']['combustible'] for r in registros] == [50,80]
        assert all(r['datos']['responsable']['username']=='admin' for r in registros)
        assert client.get('/api/lanchas/999/historial').status_code == 404
    with TestClient(app, headers=HEADERS) as client:
        assert entrar(client).status_code == 200
        assert len(client.get('/api/lanchas').json()) == 1
    engine.dispose()


def test_seguridad(monkeypatch):
    with TestClient(app, headers=HEADERS) as client:
        preparar_usuario()
        assert client.get('/api/auth/me').status_code == 401
        assert client.get('/api/lanchas/1/historial').status_code == 401
        assert client.post('/api/lanchas', json={'nombre':'x','cliente':'x','patente':'XX'}).status_code == 401
        assert client.put('/api/lanchas/1', json={'nombre':'x','cliente':'x','patente':'XX'}).status_code == 401
        assert client.post('/api/auth/login', json={'username':'desconocido','password':'0000'}).status_code == 401
        assert client.post('/api/auth/login', json={'username':'admin','password':'9999'}).status_code == 401
        r=entrar(client)
        assert r.status_code == 200
        assert 'httponly' in r.headers['set-cookie'].lower()
        token=client.cookies.get(COOKIE)
        with SessionLocal() as db:
            assert all(s.token_hash != token for s in db.scalars(select(Sesion)))
        assert client.get('/api/auth/me').json()['username']=='admin'
        assert client.post('/api/auth/logout', headers={'X-Guarderia':'0'}).status_code == 403
        assert client.post('/api/auth/logout').status_code == 200
        client.cookies.set(COOKIE, token)
        assert client.get('/api/lanchas').status_code == 401
        client.cookies.clear()
        monkeypatch.setenv('APP_ENV','production')
        assert entrar(client).status_code == 401
        monkeypatch.delenv('APP_ENV')
        assert entrar(client).status_code == 200
        with SessionLocal() as db:
            u=db.scalar(select(Usuario).where(Usuario.username=='admin'))
            u.activo=False;db.commit()
        assert client.get('/api/lanchas').status_code == 401
        with SessionLocal() as db:
            u=db.scalar(select(Usuario).where(Usuario.username=='admin'))
            u.activo=True;db.commit()
        for _ in range(5):
            assert client.post('/api/auth/login',json={'username':'admin','password':'incorrecta'}).status_code == 401
        assert entrar(client).status_code == 429


def test_perfiles_y_expiracion():
    import time
    with TestClient(app, headers=HEADERS) as client:
        with SessionLocal() as db:
            db.add(Usuario(username='operario1',nombre='Operario de prueba',password_hash=PH.hash('1234'),rol='operario',solo_prueba=True))
            db.commit()
        assert client.post('/api/auth/login',json={'username':'Operario1','password':'1234'}).json()['rol']=='operario'
        datos={'nombre':'Otra lancha','cliente':'Cliente ficticio','patente':'OP-01'}
        r=client.post('/api/lanchas',json=datos)
        assert r.status_code==201
        assert client.get(f"/api/lanchas/{r.json()['id']}/historial").json()[0]['datos']['responsable']['username']=='operario1'
        from backend.auth import hash_token
        with SessionLocal() as db:
            sesion=db.get(Sesion,hash_token(client.cookies.get(COOKIE)))
            sesion.expira=int(time.time())-1
            db.commit()
        assert client.get('/api/lanchas').status_code==401
