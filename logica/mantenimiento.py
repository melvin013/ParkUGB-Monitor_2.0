"""Espacios en mantenimiento o construcción: se bloquean y se muestran con alerta en el panel."""
from datos.config import MOTIVOS_MANTENIMIENTO, ZONAS

TEXTO_MOTIVO = {"Mantenimiento": "mantenimiento", "Construcción": "construcción", "Limpieza": "limpieza", "Otro": "mantenimiento"}


def numero(e):
    return int(e["id"][1:])


def total_zona(espacios, zona):
    return sum(1 for e in espacios if e["zona"] == zona)


def poner(espacios, zona, desde, hasta, motivo):
    """Bloquea los espacios `desde`..`hasta` de la zona. Devuelve los ids afectados o lanza ValueError."""
    if zona not in ZONAS:
        raise ValueError(f"La zona «{zona}» no existe.")
    if motivo not in MOTIVOS_MANTENIMIENTO:
        raise ValueError("Seleccione un motivo válido.")
    if not isinstance(desde, int) or not isinstance(hasta, int) or desde < 1 or hasta < desde:
        raise ValueError("El rango no es válido: «desde» debe ser menor o igual que «hasta» y mayor que 0.")
    total = total_zona(espacios, zona)
    if hasta > total:
        raise ValueError(f"La zona {zona} solo tiene {total} espacios.")
    afectados = [e for e in espacios if e["zona"] == zona and desde <= numero(e) <= hasta]
    ya = [e["id"] for e in afectados if e.get("mantenimiento")]
    if ya:
        raise ValueError(f"Ya están en mantenimiento: {', '.join(ya[:5])}{'…' if len(ya) > 5 else ''}.")
    con_reserva = [e["id"] for e in afectados if e.get("reserva")]
    if con_reserva:
        raise ValueError(f"El espacio {con_reserva[0]} tiene una reserva activa. Cancele o finalice la reserva primero.")
    for e in afectados:
        e["mantenimiento"], e["ocupado"] = motivo, False
    return [e["id"] for e in afectados]


def quitar(espacios, zona, desde, hasta):
    """Libera los espacios `desde`..`hasta` de la zona. Devuelve cuántos se liberaron."""
    n = 0
    for e in espacios:
        if e["zona"] == zona and desde <= numero(e) <= hasta and e.get("mantenimiento"):
            e["mantenimiento"] = None
            n += 1
    return n


def rangos(espacios, zona):
    """Lista de (motivo, desde, hasta) con los espacios consecutivos de igual motivo agrupados."""
    out = []
    for e in sorted((e for e in espacios if e["zona"] == zona and e.get("mantenimiento")), key=numero):
        n = numero(e)
        if out and out[-1][0] == e["mantenimiento"] and out[-1][2] == n - 1:
            out[-1][2] = n
        else:
            out.append([e["mantenimiento"], n, n])
    return [tuple(r) for r in out]


def texto_rango(desde, hasta):
    return f"espacio {desde}" if desde == hasta else f"espacios {desde} al {hasta}"


def alertas(espacios):
    """Frases como «Zona C · espacios 1 al 4 en mantenimiento»."""
    res = []
    for z in ZONAS:
        total = total_zona(espacios, z)
        for motivo, d, h in rangos(espacios, z):
            alcance = "toda la zona" if (d, h) == (1, total) else texto_rango(d, h)
            res.append(f"Zona {z} · {alcance} en {TEXTO_MOTIVO.get(motivo, 'mantenimiento')}")
    return res
