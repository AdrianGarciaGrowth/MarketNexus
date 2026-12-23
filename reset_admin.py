"""Restablecer la clave localmente con acceso del propietario al servidor."""
from getpass import getpass, GetPassWarning
import warnings
import os
import sys
from pathlib import Path

def main():
    warnings.simplefilter("error", GetPassWarning)
    if not sys.stdin.isatty():
        raise SystemExit("Abre una terminal interactiva privada.")
    path=Path(os.environ.get("DATABASE_PATH",str(Path.home()/"private_marketnexus"/"crm.sqlite3")))
    if not path.is_file():
        raise SystemExit("No se encontró la base de datos. Revisa DATABASE_PATH.")
    import app
    app.DB=path
    password=getpass("Nueva contraseña de administración (16 a 128 caracteres): ")
    if not 16<=len(password)<=128 or password.strip()!=password or not password.isprintable():
        raise SystemExit("Formato no válido. No se hicieron cambios.")
    if getpass("Repite la contraseña: ")!=password:
        raise SystemExit("Las contraseñas no coinciden.")
    with app.db() as c:
        c.execute("BEGIN IMMEDIATE")
        old=app.admin_record(c)
        if app.password_matches(old,password):
            raise SystemExit("Elige una contraseña diferente.")
        app.store_password(c,password,old)
    print("Contraseña actualizada. Vuelve a iniciar sesión en el panel.")

if __name__=="__main__":
    main()
