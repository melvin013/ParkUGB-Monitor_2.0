"""Autenticación: contraseñas con sal y PBKDF2, y gestión de cuentas por rol."""
import hashlib
import hmac
import re
import secrets

from datos import db
from datos.config import ROLES, USUARIOS_DEMO

ITERACIONES = 120_000


def _calcular_hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERACIONES)


def _generar(password):
    salt = secrets.token_bytes(16)
    return salt.hex(), _calcular_hash(password, salt).hex()


def validar_cuenta(usuario, nombre, rol, password):
    errores = []
    if not re.fullmatch(r"[a-z0-9_.]{3,20}", usuario or ""):
        errores.append("El usuario debe tener de 3 a 20 caracteres: minúsculas, números, punto o guion bajo.")
    if len((nombre or "").strip()) < 3:
        errores.append("Escriba el nombre completo.")
    if rol not in ROLES:
        errores.append("Seleccione un rol válido.")
    if len(password or "") < 6:
        errores.append("La contraseña debe tener al menos 6 caracteres.")
    return errores


def crear_usuario(usuario, nombre, rol, password, aula=None):
    """Crea una cuenta. Lanza ValueError con el motivo si no es válida."""
    usuario = (usuario or "").strip().lower()
    errores = validar_cuenta(usuario, nombre, rol, password)
    if errores:
        raise ValueError(" ".join(errores))
    if db.obtener_usuario(usuario):
        raise ValueError("Ese usuario ya existe.")
    salt, hash_ = _generar(password)
    if not db.crear_usuario(usuario, nombre.strip(), rol, (aula or None), salt, hash_):
        raise ValueError("No se pudo guardar la cuenta en la base de datos.")


def autenticar(usuario, password, rol_esperado=None):
    """Devuelve (cuenta, None) si las credenciales son correctas, o (None, mensaje)."""
    cuenta = db.obtener_usuario((usuario or "").strip().lower())
    if not cuenta or not hmac.compare_digest(
            _calcular_hash(password or "", bytes.fromhex(cuenta["salt"])).hex(), cuenta["hash"]):
        return None, "Usuario o contraseña incorrectos."
    if not cuenta["activo"]:
        return None, "Esta cuenta está desactivada. Consulte al administrador."
    if rol_esperado and cuenta["rol"] != rol_esperado:
        return None, f"Esta cuenta no es de tipo {ROLES[rol_esperado]}. Use la pestaña de su rol."
    return {k: cuenta[k] for k in ("usuario", "nombre", "rol", "aula")}, None


def cambiar_password(usuario, nueva):
    if len(nueva or "") < 6:
        raise ValueError("La contraseña debe tener al menos 6 caracteres.")
    salt, hash_ = _generar(nueva)
    return db.actualizar_password(usuario, salt, hash_)


def sembrar_usuarios():
    """Crea las cuentas de demostración si la base está vacía."""
    if db.contar_usuarios() == 0:
        for usuario, nombre, rol, aula, password in USUARIOS_DEMO:
            crear_usuario(usuario, nombre, rol, password, aula)
