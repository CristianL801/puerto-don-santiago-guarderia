import os
from tempfile import TemporaryDirectory
from pathlib import Path

# Configurar una base aislada ANTES de importar la aplicación.
_temp = TemporaryDirectory()
os.environ['DATABASE_URL'] = f'sqlite:///{Path(_temp.name) / "test.db"}'
from fastapi.testclient import TestClient
from backend.main import app
from backend.database import engine

def test_flujo_completo():
    with TestClient(app) as client:
        assert client.get('/').status_code == 200
        assert client.get('/css/styles.css').status_code == 200
        assert client.get('/js/app.js').status_code == 200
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
        assert client.get('/api/lanchas/999/historial').status_code == 404
    with TestClient(app) as client:
        assert len(client.get('/api/lanchas').json()) == 1
    engine.dispose()
