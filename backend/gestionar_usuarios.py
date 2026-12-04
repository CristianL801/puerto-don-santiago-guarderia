import argparse
from getpass import getpass
from sqlalchemy import select, delete
from .auth import PH, crear_tablas, normalizar_usuario, usuario_valido
from .database import SessionLocal
from .models import Usuario, Sesion


def main():
    parser = argparse.ArgumentParser(description='Administración local de perfiles de guardería')
    parser.add_argument('accion', choices=['crear', 'clave', 'desactivar', 'activar', 'listar'])
    parser.add_argument('username', nargs='?')
    parser.add_argument('--nombre')
    parser.add_argument('--rol', choices=['admin', 'operario'], default='operario')
    parser.add_argument('--prueba', action='store_true', help='Permite contraseña corta; cuenta bloqueada en producción')
    args = parser.parse_args()
    username = normalizar_usuario(args.username or '')
    if args.accion != 'listar' and not usuario_valido(username):
        parser.error('Usuario: 3 a 40 caracteres, letras, números, punto, guion o guion bajo.')
    crear_tablas()
    with SessionLocal() as db:
        if args.accion == 'listar':
            for u in db.scalars(select(Usuario).order_by(Usuario.username)):
                print(u.username, u.nombre, u.rol, 'activo' if u.activo else 'inactivo', '(solo prueba)' if u.solo_prueba else '')
            return
        u = db.scalar(select(Usuario).where(Usuario.username == username))
        if args.accion == 'crear' and u:
            parser.error('Ese usuario ya existe.')
        if args.accion != 'crear' and not u:
            parser.error('No existe ese usuario.')
        if args.accion in ('crear', 'clave'):
            password = getpass('Contraseña: ')
            if password != getpass('Repetir contraseña: '):
                parser.error('Las contraseñas no coinciden.')
            if not (4 if args.prueba else 12) <= len(password) <= 256 or password.isspace():
                parser.error('Usa entre 12 y 256 caracteres (4 solo en modo prueba).')
            if args.accion == 'crear':
                nombre = (args.nombre or username).strip()
                if not nombre or len(nombre) > 120:
                    parser.error('Nombre inválido.')
                u = Usuario(username=username, nombre=nombre, rol=args.rol)
                db.add(u)
            u.password_hash = PH.hash(password)
            u.solo_prueba = args.prueba
            u.intentos = 0
            u.bloqueado_hasta = 0
        else:
            u.activo = args.accion == 'activar'
        db.flush()
        db.execute(delete(Sesion).where(Sesion.usuario_id == u.id))
        db.commit()
        print('Operación completada:', username)

if __name__ == '__main__':
    main()
