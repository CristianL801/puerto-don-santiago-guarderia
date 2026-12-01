from datetime import datetime, timezone
from sqlalchemy import String, Text, Integer, DateTime, ForeignKey, JSON, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column
from .database import Base

def now():
    return datetime.now(timezone.utc)

class Lancha(Base):
    __tablename__ = 'lanchas'
    __table_args__ = (CheckConstraint('combustible IS NULL OR (combustible >= 0 AND combustible <= 100)', name='ck_combustible'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100))
    cliente: Mapped[str] = mapped_column(String(120))
    patente: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    marca: Mapped[str] = mapped_column(String(80), default='')
    color: Mapped[str] = mapped_column(String(60), default='')
    estado: Mapped[str] = mapped_column(String(30))
    condicion: Mapped[str] = mapped_column(String(30))
    carro: Mapped[str] = mapped_column(String(30))
    patente_carro: Mapped[str] = mapped_column(String(20), default='')
    ubicacion: Mapped[str] = mapped_column(String(100), default='')
    combustible: Mapped[int | None] = mapped_column(Integer, nullable=True)
    inventario: Mapped[str] = mapped_column(Text, default='')
    notas: Mapped[str] = mapped_column(Text, default='')
    actualizado: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class Historial(Base):
    __tablename__ = 'historial'
    id: Mapped[int] = mapped_column(primary_key=True)
    lancha_id: Mapped[int] = mapped_column(ForeignKey('lanchas.id'), index=True)
    accion: Mapped[str] = mapped_column(String(20))
    fecha: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    datos: Mapped[dict] = mapped_column(JSON)
