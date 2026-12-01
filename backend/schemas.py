from datetime import datetime
from typing import Literal, Annotated
from pydantic import BaseModel, Field, ConfigDict, StringConstraints, field_validator, model_validator
Texto = Annotated[str, StringConstraints(strip_whitespace=True)]
class LanchaDatos(BaseModel):
    nombre: Texto = Field(min_length=1, max_length=100)
    cliente: Texto = Field(min_length=1, max_length=120)
    patente: Texto = Field(min_length=2, max_length=20)
    marca: Texto = Field(default='', max_length=80)
    color: Texto = Field(default='', max_length=60)
    estado: Literal['En guardería','En revisión','Fuera del puerto'] = 'En guardería'
    condicion: Literal['Sin revisar','Buena','Con observaciones'] = 'Sin revisar'
    carro: Literal['Sin carro','Guardería','Playa','Se lo llevó','Sin confirmar'] = 'Sin confirmar'
    patente_carro: Texto = Field(default='', max_length=20)
    ubicacion: Texto = Field(default='', max_length=100)
    combustible: int | None = Field(default=None, ge=0, le=100)
    inventario: Texto = Field(default='', max_length=4000)
    notas: Texto = Field(default='', max_length=4000)
    @field_validator('patente','patente_carro')
    @classmethod
    def placa(cls, value):
        import re
        value = value.upper().replace(' ', '')
        if value and not re.fullmatch(r'[A-Z0-9-]{2,20}', value):
            raise ValueError('Patente inválida')
        return value
    @model_validator(mode='after')
    def revisar_carro(self):
        if self.carro == 'Sin carro' and self.patente_carro:
            raise ValueError('Una lancha sin carro no puede tener patente de carro')
        return self

class LanchaSalida(LanchaDatos):
    model_config = ConfigDict(from_attributes=True)
    id: int
    actualizado: datetime

class HistorialSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    accion: str
    fecha: datetime
    datos: dict
