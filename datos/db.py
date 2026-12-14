"""Persistencia en SQLite: usuarios, reservas, mantenimientos, excursiones, historial y eventos.

Si ocurre un error de base de datos, las funciones no detienen la aplicación:
devuelven False/None (escritura) o una lista vacía (lectura) y registran el error.
"""
import logging
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

RUTA = Path(__file__).parent / "parkugb.db"
log = logging.getLogger(__name__)

ESQUEMA = """
CREATE TABLE IF NOT EXISTS historial (id INTEGER PRIMARY KEY AUTOINCREMENT, hora TEXT NOT NULL, ocupados INTEGER NOT NULL, total INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS eventos (id INTEGER PRIMARY KEY AUTOINCREMENT, hora TEXT NOT NULL, tipo TEXT NOT NULL, detalle TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS usuarios (
    usuario TEXT PRIMARY KEY, nombre TEXT NOT NULL, rol TEXT NOT NULL, aula TEXT,
    salt TEXT NOT NULL, hash TEXT NOT NULL, activo INTEGER NOT NULL DEFAULT 1, creado TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS reservas (
    id INTEGER PRIMARY KEY AUTOINCREMENT, creada TEXT NOT NULL, visitante TEXT NOT NULL, documento TEXT NOT NULL,
    telefono TEXT, vehiculo TEXT NOT NULL, placa TEXT NOT NULL, visita_a TEXT NOT NULL, motivo TEXT NOT NULL,
    zona TEXT NOT NULL, espacio TEXT NOT NULL, horas INTEGER NOT NULL, estado TEXT NOT NULL, vigilante TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS mantenimientos (
    id INTEGER PRIMARY KEY AUTOINCREMENT, creado TEXT NOT NULL, zona TEXT NOT NULL, desde INTEGER NOT NULL,
    hasta INTEGER NOT NULL, motivo TEXT NOT NULL, estado TEXT NOT NULL, registrado_por TEXT NOT NULL, finalizado TEXT);
CREATE TABLE IF NOT EXISTS excursiones (
    id INTEGER PRIMARY KEY AUTOINCREMENT, creada TEXT NOT NULL, docente TEXT NOT NULL, usuario TEXT NOT NULL, destino TEXT NOT NULL,
    asignatura TEXT, fecha TEXT NOT NULL, hora_salida TEXT NOT NULL, hora_regreso TEXT NOT NULL, buses INTEGER NOT NULL,
    estudiantes INTEGER NOT NULL, notas TEXT, estado TEXT NOT NULL);
"""


def ahora():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _ejecutar(sql, params=(), consulta=False, insertar=False):
    try:
        with closing(sqlite3.connect(RUTA)) as conn:
            conn.row_factory = sqlite3.Row
            cur = conn.execute(sql, params)
            conn.commit()
            if consulta:
                return [dict(f) for f in cur.fetchall()]
            return cur.lastrowid if insertar else True
    except sqlite3.Error as err:
        log.error("Error de base de datos: %s", err)
        return [] if consulta else (None if insertar else False)


def crear_tablas():
    try:
        with closing(sqlite3.connect(RUTA)) as conn:
            conn.executescript(ESQUEMA)
            columnas = {f[1] for f in conn.execute("PRAGMA table_info(reservas)")}
            if "fecha" not in columnas:                       # bases de datos creadas antes de las reservas por día
                conn.execute("ALTER TABLE reservas ADD COLUMN fecha TEXT")
            conn.commit()
        return True
    except sqlite3.Error as err:
        log.error("No se pudo crear la base de datos: %s", err)
        return False


# ---------- historial y eventos ----------
def guardar_historial(ocupados, total):
    return _ejecutar("INSERT INTO historial (hora, ocupados, total) VALUES (?,?,?)", (ahora(), ocupados, total))


def registrar_evento(tipo, detalle):
    return _ejecutar("INSERT INTO eventos (hora, tipo, detalle) VALUES (?,?,?)", (ahora(), tipo, detalle))


def obtener_historial(limite=500):
    filas = _ejecutar("SELECT hora, ocupados, total FROM historial ORDER BY id DESC LIMIT ?", (limite,), consulta=True)
    return filas[::-1]


def obtener_eventos(limite=30):
    return _ejecutar("SELECT hora, tipo, detalle FROM eventos ORDER BY id DESC LIMIT ?", (limite,), consulta=True)


def limpiar_historial():
    return _ejecutar("DELETE FROM historial") and _ejecutar("DELETE FROM eventos")


# ---------- usuarios ----------
def crear_usuario(usuario, nombre, rol, aula, salt, hash_):
    return _ejecutar("INSERT INTO usuarios (usuario, nombre, rol, aula, salt, hash, activo, creado) VALUES (?,?,?,?,?,?,1,?)",
                     (usuario, nombre, rol, aula, salt, hash_, ahora()))


def obtener_usuario(usuario):
    filas = _ejecutar("SELECT * FROM usuarios WHERE usuario = ?", (usuario,), consulta=True)
    return filas[0] if filas else None


def listar_usuarios():
    return _ejecutar("SELECT usuario, nombre, rol, aula, activo, creado FROM usuarios ORDER BY rol, usuario", consulta=True)


def contar_usuarios():
    filas = _ejecutar("SELECT COUNT(*) AS n FROM usuarios", consulta=True)
    return filas[0]["n"] if filas else 0


def actualizar_activo(usuario, activo):
    return _ejecutar("UPDATE usuarios SET activo = ? WHERE usuario = ?", (int(activo), usuario))


def actualizar_password(usuario, salt, hash_):
    return _ejecutar("UPDATE usuarios SET salt = ?, hash = ? WHERE usuario = ?", (salt, hash_, usuario))


# ---------- reservas de visitas ----------
def crear_reserva(d):
    return _ejecutar(
        "INSERT INTO reservas (creada, visitante, documento, telefono, vehiculo, placa, visita_a, motivo, zona, espacio, horas, estado, vigilante)"
        " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (ahora(), d["visitante"], d["documento"], d.get("telefono", ""), d["vehiculo"], d["placa"], d["visita_a"],
         d["motivo"], d["zona"], d["espacio"], d["horas"], "Reservada", d["vigilante"]), insertar=True)


def crear_reserva_simple(nombre, fecha, zona, espacio, registrado_por):
    """Reserva con solo lo necesario: nombre, día y espacio asignado. Los demás campos de la tabla quedan con valores neutros."""
    vehiculo = "Moto" if zona == "D" else "Carro"
    return _ejecutar(
        "INSERT INTO reservas (creada, visitante, documento, telefono, vehiculo, placa, visita_a, motivo, zona, espacio, horas, estado, vigilante, fecha)"
        " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (ahora(), nombre, "-", "", vehiculo, "-", "-", nombre, zona, espacio, 0, "Reservada", registrado_por, fecha), insertar=True)


def actualizar_estado_reserva(reserva_id, estado):
    return _ejecutar("UPDATE reservas SET estado = ? WHERE id = ?", (estado, reserva_id))


def obtener_reservas(limite=200):
    return _ejecutar("SELECT * FROM reservas ORDER BY id DESC LIMIT ?", (limite,), consulta=True)


def obtener_reservas_activas():
    return _ejecutar("SELECT * FROM reservas WHERE estado IN ('Reservada','En curso')", consulta=True)


# ---------- mantenimiento / construcción ----------
def crear_mantenimiento(zona, desde, hasta, motivo, registrado_por):
    return _ejecutar("INSERT INTO mantenimientos (creado, zona, desde, hasta, motivo, estado, registrado_por) VALUES (?,?,?,?,?,'Activo',?)",
                     (ahora(), zona, desde, hasta, motivo, registrado_por), insertar=True)


def finalizar_mantenimiento(mant_id):
    return _ejecutar("UPDATE mantenimientos SET estado = 'Finalizado', finalizado = ? WHERE id = ?", (ahora(), mant_id))


def obtener_mantenimientos(limite=200):
    return _ejecutar("SELECT * FROM mantenimientos ORDER BY id DESC LIMIT ?", (limite,), consulta=True)


def obtener_mantenimientos_activos():
    return _ejecutar("SELECT * FROM mantenimientos WHERE estado = 'Activo' ORDER BY zona, desde", consulta=True)


# ---------- excursiones (buses en la calle) ----------
def crear_excursion(d):
    return _ejecutar(
        "INSERT INTO excursiones (creada, docente, usuario, destino, asignatura, fecha, hora_salida, hora_regreso, buses, estudiantes, notas, estado)"
        " VALUES (?,?,?,?,?,?,?,?,?,?,?,'Programada')",
        (ahora(), d["docente"], d["usuario"], d["destino"], d.get("asignatura", ""), d["fecha"], d["hora_salida"], d["hora_regreso"],
         d["buses"], d["estudiantes"], d.get("notas", "")), insertar=True)


def actualizar_estado_excursion(excursion_id, estado):
    return _ejecutar("UPDATE excursiones SET estado = ? WHERE id = ?", (estado, excursion_id))


def obtener_excursiones(desde=None, limite=300):
    """Excursiones ordenadas por fecha y hora; con `desde` (AAAA-MM-DD) solo las de ese día en adelante."""
    if desde:
        return _ejecutar("SELECT * FROM excursiones WHERE fecha >= ? ORDER BY fecha, hora_salida LIMIT ?", (desde, limite), consulta=True)
    return _ejecutar("SELECT * FROM excursiones ORDER BY fecha DESC, hora_salida LIMIT ?", (limite,), consulta=True)
