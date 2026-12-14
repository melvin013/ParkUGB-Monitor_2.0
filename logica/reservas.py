"""Reservas para visitas. El vigilante elige cualquier espacio general libre (no los de discapacidad ni embarazadas)."""
import re
from datetime import datetime

from datos.config import ZONA_MOTOS, ZONAS_CARRO

VEHICULOS = ("Carro", "Moto")
TIPOS_RESERVABLES = ("normal", "moto")


def zonas_para(vehiculo):
    return list(ZONAS_CARRO) if vehiculo == "Carro" else [ZONA_MOTOS]


def espacios_reservables(espacios, zona):
    return [e for e in espacios if e["zona"] == zona and e["tipo"] in TIPOS_RESERVABLES
            and not e["ocupado"] and not e.get("reserva") and not e.get("mantenimiento")]


def validar(d):
    """Valida el formulario de reserva. Devuelve la lista de errores (vacía si todo está bien)."""
    errores = []
    if len((d.get("visitante") or "").strip()) < 3:
        errores.append("Escriba el nombre completo de la visita (mínimo 3 letras).")
    if not re.fullmatch(r"[A-Za-z0-9\-]{5,20}", (d.get("documento") or "").strip()):
        errores.append("El documento debe tener entre 5 y 20 letras, números o guiones.")
    if d.get("telefono") and not re.fullmatch(r"[0-9+\- ]{8,15}", d["telefono"].strip()):
        errores.append("El teléfono debe tener entre 8 y 15 dígitos.")
    if d.get("vehiculo") not in VEHICULOS:
        errores.append("Seleccione el tipo de vehículo.")
    if not re.fullmatch(r"[A-Z0-9\-]{5,8}", (d.get("placa") or "").strip().upper()):
        errores.append("La placa debe tener entre 5 y 8 letras, números o guiones.")
    if len((d.get("visita_a") or "").strip()) < 3:
        errores.append("Indique a quién o a qué área visita.")
    if len((d.get("motivo") or "").strip()) < 3:
        errores.append("Indique el motivo de la visita.")
    if not isinstance(d.get("horas"), int) or not 1 <= d["horas"] <= 8:
        errores.append("La duración debe ser de 1 a 8 horas.")
    if not d.get("espacio"):
        errores.append("Toque en el mapa el espacio que desea reservar.")
    return errores


def _buscar(espacios, espacio_id):
    for e in espacios:
        if e["id"] == espacio_id:
            return e
    raise ValueError(f"El espacio {espacio_id} no existe.")


def marcar_reservado(espacios, espacio_id, reserva_id):
    e = _buscar(espacios, espacio_id)
    if e["tipo"] not in TIPOS_RESERVABLES:
        raise ValueError("Los espacios de discapacidad, embarazadas y espera no se pueden reservar.")
    if e["ocupado"] or e.get("reserva") or e.get("mantenimiento"):
        raise ValueError(f"El espacio {espacio_id} ya no está disponible.")
    e["reserva"] = reserva_id


def marcar_llegada(espacios, espacio_id):
    _buscar(espacios, espacio_id)["ocupado"] = True


def liberar(espacios, espacio_id):
    e = _buscar(espacios, espacio_id)
    e["ocupado"], e["reserva"] = False, None


# ---------- reserva simple: nombre, día y parqueo asignado ----------
DIAS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre")


def dia_texto(fecha):
    """'2026-12-01' -> 'martes 1 de diciembre'."""
    try:
        d = datetime.strptime(fecha, "%Y-%m-%d")
    except (TypeError, ValueError):
        return "sin fecha"
    return f"{DIAS[d.weekday()]} {d.day} de {MESES[d.month - 1]}"


def validar_simple(nombre, fecha, hoy=None):
    """Errores de una reserva simple (lista vacía si todo está bien)."""
    hoy = hoy or datetime.now().strftime("%Y-%m-%d")
    errores = []
    if len((nombre or "").strip()) < 3:
        errores.append("Escriba el nombre de la reserva, por ejemplo «Visita del Ministerio de Educación».")
    try:
        datetime.strptime(fecha or "", "%Y-%m-%d")
        if fecha < hoy:
            errores.append("El día no puede ser anterior a hoy.")
    except (ValueError, TypeError):
        errores.append("Elija el día de la reserva.")
    return errores


def candidatos(espacios, zona, reservados_ese_dia=(), solo_libres=True):
    """Ids de los espacios generales de la zona que se pueden reservar. `reservados_ese_dia`: ya reservados para ese día;
    `solo_libres`: para el día de hoy, además deben estar libres ahora."""
    return sorted(e["id"] for e in espacios
                  if e["zona"] == zona and e["tipo"] in TIPOS_RESERVABLES and not e.get("mantenimiento") and e["id"] not in reservados_ese_dia
                  and (not solo_libres or (not e["ocupado"] and not e.get("reserva"))))


def asignar(espacios, zona, cantidad, reservados_ese_dia=(), solo_libres=True):
    """Elige `cantidad` espacios de la zona, juntos si es posible. Devuelve la lista de ids (puede ser más corta si no hay suficientes)."""
    libres = candidatos(espacios, zona, reservados_ese_dia, solo_libres)
    if cantidad <= 1 or len(libres) <= cantidad:
        return libres[:cantidad]
    numeros = [int(i[1:]) for i in libres]
    for i in range(len(libres) - cantidad + 1):                     # primero un tramo seguido
        if numeros[i + cantidad - 1] - numeros[i] == cantidad - 1:
            return libres[i:i + cantidad]
    return libres[:cantidad]
