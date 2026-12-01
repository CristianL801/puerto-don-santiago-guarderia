from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from .database import Base, engine, get_db, ROOT
from .models import Lancha, Historial, now
from .schemas import LanchaDatos, LanchaSalida, HistorialSalida

@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    yield

app = FastAPI(title='Puerto Don Santiago | Guardería', version='0.1.0', lifespan=lifespan)

def buscar(id: int, db: Session):
    lancha = db.get(Lancha, id)
    if lancha is None:
        raise HTTPException(404, 'Embarcación no encontrada')
    return lancha

def guardar(db: Session, lancha: Lancha, accion: str):
    try:
        db.flush()
        datos = LanchaDatos.model_validate(LanchaSalida.model_validate(lancha).model_dump()).model_dump(mode='json')
        db.add(Historial(lancha_id=lancha.id, accion=accion, datos=datos))
        db.commit()
        db.refresh(lancha)
        return lancha
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, 'Ya existe una embarcación con esa patente o hay un conflicto de datos')

@app.get('/api/lanchas', response_model=list[LanchaSalida])
def listar(db: Session = Depends(get_db)):
    return db.scalars(select(Lancha).order_by(Lancha.actualizado.desc(), Lancha.id.desc())).all()

@app.post('/api/lanchas', response_model=LanchaSalida, status_code=201)
def crear(datos: LanchaDatos, db: Session = Depends(get_db)):
    lancha = Lancha(**datos.model_dump())
    db.add(lancha)
    return guardar(db, lancha, 'Registro')

@app.put('/api/lanchas/{id}', response_model=LanchaSalida)
def editar(id: int, datos: LanchaDatos, db: Session = Depends(get_db)):
    lancha = buscar(id, db)
    for campo, valor in datos.model_dump().items():
        setattr(lancha, campo, valor)
    lancha.actualizado = now()
    return guardar(db, lancha, 'Actualización')

@app.get('/api/lanchas/{id}/historial', response_model=list[HistorialSalida])
def historial(id: int, db: Session = Depends(get_db)):
    buscar(id, db)
    return db.scalars(select(Historial).where(Historial.lancha_id == id).order_by(Historial.id.desc())).all()

app.mount('/', StaticFiles(directory=ROOT / 'frontend', html=True), name='frontend')
