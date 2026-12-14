"""Excursiones: los docentes las programan y la calle de abordaje reserva lugares para los buses.

La calle tiene `LUGARES_BUSES` lugares. Una excursión ocupa tantos lugares como buses lleve, desde 30 minutos antes de la
salida hasta la hora de regreso. Dos excursiones del mismo día que se crucen en horario no pueden pasar de ese total.
"""
from datetime import datetime, timedelta

from datos.config import ANTICIPACION_BUS, LUGARES_BUSES

ESTADOS_ACTIVOS = ("Programada",)
CAPACIDAD_BUS = 45                 # estudiantes por bus, para avisar si el grupo no cabe


def _hora(texto):
    return datetime.strptime(texto, "%H:%M")


def _ventana(e):
    """(inicio, fin) de la ocupación de la calle, en minutos desde la medianoche."""
    ini = _hora(e["hora_salida"])
    fin = _hora(e["hora_regreso"])
    return ini.hour * 60 + ini.minute - ANTICIPACION_BUS, fin.hour * 60 + fin.minute


def buses_ocupados(excursiones, fecha, hora_salida, hora_regreso, excepto=None):
    """Máximo de buses que coinciden en la calle durante el horario dado, de las excursiones activas de esa fecha."""
    nueva = {"hora_salida": hora_salida, "hora_regreso": hora_regreso}
    n_ini, n_fin = _ventana(nueva)
    cruzan = [e for e in excursiones if e["fecha"] == fecha and e["estado"] in ESTADOS_ACTIVOS and e["id"] != excepto
              and _ventana(e)[0] < n_fin and _ventana(e)[1] > n_ini]
    puntos = sorted({max(n_ini, _ventana(e)[0]) for e in cruzan} | {n_ini})
    return max((sum(e["buses"] for e in cruzan if _ventana(e)[0] <= t < _ventana(e)[1]) for t in puntos), default=0)


def validar(d, existentes=(), hoy=None):
    """Errores del formulario de excursión (lista vacía si todo está bien)."""
    hoy = hoy or datetime.now().strftime("%Y-%m-%d")
    errores = []
    if len((d.get("destino") or "").strip()) < 3:
        errores.append("Escriba el destino de la excursión (mínimo 3 letras).")
    try:
        datetime.strptime(d.get("fecha") or "", "%Y-%m-%d")
        if d["fecha"] < hoy:
            errores.append("La fecha no puede ser anterior a hoy.")
    except ValueError:
        errores.append("Elija una fecha válida.")
    try:
        salida, regreso = _hora(d.get("hora_salida") or ""), _hora(d.get("hora_regreso") or "")
        if regreso <= salida:
            errores.append("La hora de regreso debe ser posterior a la de salida.")
    except ValueError:
        errores.append("Indique las horas de salida y regreso.")
        salida = regreso = None
    if not isinstance(d.get("buses"), int) or not 1 <= d["buses"] <= LUGARES_BUSES:
        errores.append(f"La calle tiene lugar para 1 a {LUGARES_BUSES} buses.")
    if not isinstance(d.get("estudiantes"), int) or not 1 <= d["estudiantes"] <= 300:
        errores.append("Indique cuántos estudiantes irán (1 a 300).")
    elif isinstance(d.get("buses"), int) and d["buses"] >= 1 and d["estudiantes"] > d["buses"] * CAPACIDAD_BUS:
        errores.append(f"{d['estudiantes']} estudiantes no caben en {d['buses']} bus(es): calcule unos {CAPACIDAD_BUS} por bus.")
    if not errores:
        ocupados = buses_ocupados(existentes, d["fecha"], d["hora_salida"], d["hora_regreso"])
        if ocupados + d["buses"] > LUGARES_BUSES:
            libres = max(0, LUGARES_BUSES - ocupados)
            errores.append(f"La calle solo tiene {LUGARES_BUSES} lugares para buses y en ese horario ya hay {ocupados} reservados "
                           f"(quedan {libres}). Cambie la hora o pida menos buses.")
    return errores


def de_hoy(excursiones, hoy):
    return [e for e in excursiones if e["fecha"] == hoy and e["estado"] in ESTADOS_ACTIVOS]


def proximas(excursiones, hoy, dias=14):
    limite = (datetime.strptime(hoy, "%Y-%m-%d") + timedelta(days=dias)).strftime("%Y-%m-%d")
    return sorted((e for e in excursiones if hoy <= e["fecha"] <= limite and e["estado"] in ESTADOS_ACTIVOS),
                  key=lambda e: (e["fecha"], e["hora_salida"]))


def buses_en_calle(excursiones, ahora):
    """Estado de cada lugar de bus en este momento: lista de LUGARES_BUSES elementos.
    None = libre; {'estado': 'reservado'|'presente', 'destino', 'salida', 'regreso'} = ocupado.
    'presente' desde 30 minutos antes de la salida hasta el regreso; 'reservado' si la excursión es hoy pero aún falta."""
    hoy, minuto = ahora.strftime("%Y-%m-%d"), ahora.hour * 60 + ahora.minute
    lugares = []
    for e in sorted(de_hoy(excursiones, hoy), key=lambda x: x["hora_salida"]):
        ini, fin = _ventana(e)
        if minuto >= fin:
            continue                                   # ya regresó
        estado = "presente" if minuto >= ini else "reservado"
        lugares += [{"estado": estado, "destino": e["destino"], "salida": e["hora_salida"], "regreso": e["hora_regreso"]}] * e["buses"]
    lugares = lugares[:LUGARES_BUSES]
    return lugares + [None] * (LUGARES_BUSES - len(lugares))


def texto(e):
    """Una línea para mostrar en pantalla."""
    buses = f"{e['buses']} bus" + ("es" if e["buses"] != 1 else "")
    return f"{e['destino']} · {e['fecha']} · salida {e['hora_salida']}, regreso {e['hora_regreso']} · {buses} · {e['estudiantes']} estudiantes · {e['docente']}"
