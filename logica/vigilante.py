"""Registro manual de entradas y salidas de vehículos por zona y categoría (uso de los vigilantes)."""
from datos.config import TIPO_GENERAL, ZONA_ESPERA, ZONAS

CATEGORIAS = ("general", "discapacidad", "embarazada")


def _tipo(zona, categoria):
    if zona not in ZONAS:
        raise ValueError(f"La zona «{zona}» no existe.")
    if categoria not in CATEGORIAS:
        raise ValueError(f"La categoría «{categoria}» no existe.")
    cfg = ZONAS[zona]
    if categoria == "general":
        return "espera" if zona == ZONA_ESPERA else TIPO_GENERAL[cfg["vehiculo"]]
    if cfg["cupos"].get(categoria, 0) == 0:
        raise ValueError(f"La zona {zona} no tiene espacios para {categoria}.")
    return categoria


def registrar_entrada(espacios, zona, categoria="general"):
    """Ocupa un espacio libre de la zona. Devuelve su id, o None si no hay libres."""
    tipo = _tipo(zona, categoria)
    libres = [e for e in espacios if e["zona"] == zona and e["tipo"] == tipo
              and not e["ocupado"] and not e.get("reserva") and not e.get("mantenimiento")]
    if not libres:
        return None
    libres[0]["ocupado"] = True
    return libres[0]["id"]


def registrar_salida(espacios, zona, categoria="general"):
    """Libera un espacio ocupado de la zona. Devuelve su id, o None si no hay vehículos."""
    tipo = _tipo(zona, categoria)
    ocupados = [e for e in espacios if e["zona"] == zona and e["tipo"] == tipo
                and e["ocupado"] and not e.get("reserva") and not e.get("mantenimiento")]
    if not ocupados:
        return None
    ocupados[-1]["ocupado"] = False
    return ocupados[-1]["id"]
