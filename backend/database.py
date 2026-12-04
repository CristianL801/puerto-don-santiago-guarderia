
import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import NullPool

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / '.env')

produccion = (
    os.getenv('APP_ENV', '').lower() == 'production'
    or bool(os.getenv('VERCEL'))
)

url = os.getenv('DATABASE_URL')

if produccion and not url:
    raise RuntimeError('DATABASE_URL no configurada')

url = url or f'sqlite:///{ROOT / "guarderia.db"}'

if url.startswith('sqlite'):
    if produccion:
        raise RuntimeError('Producción requiere PostgreSQL')

    engine = create_engine(
        url,
        pool_pre_ping=True,
        connect_args={'check_same_thread': False}
    )

    @event.listens_for(engine, 'connect')
    def enable_fk(connection, _):
        connection.execute('PRAGMA foreign_keys=ON')

else:
    engine = create_engine(
        url,
        pool_pre_ping=True,
        poolclass=NullPool,
        connect_args={'prepare_threshold': None}
    )


class Base(DeclarativeBase):
    pass


SessionLocal = sessionmaker(
    bind=engine,
    expire_on_commit=False
)


def get_db():
    with SessionLocal() as session:
        yield session
