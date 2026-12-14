"""Cálculos de ocupación: porcentajes por zona y vehículo, espacios especiales y zonas llenas."""
from datos.config import AMARILLO, ROJO, TIPO_GENERAL, VERDE, ZONA_ESPERA, ZONAS

TIPOS_ESPECIALES = ("discapacidad", "embarazada")


def color_por_pct(pct):
    return ROJO if pct >= 90 else AMARILLO if pct >= 70 else VERDE


def esta_libre(e):
    """Libre = sin vehículo, sin reserva y fuera de mantenimiento."""
    return not e["ocupado"] and not e.get("reserva") and not e.get("mantenimiento")


def tipo_general(zona):
    """Tipo de espacio 'general' de la zona: normal (autos), moto o None (zona de espera)."""
    return TIPO_GENERAL.get(ZONAS[zona]["vehiculo"])


def resumen_zona(espacios, zona):
    espera = zona == ZONA_ESPERA
    sp = [e for e in espacios if e["zona"] == zona]
    base = [e for e in sp if (espera or e["tipo"] == tipo_general(zona)) and not e.get("mantenimiento")]
    libres = sum(esta_libre(e) for e in base)
    en_mant = sum(1 for e in sp if e.get("mantenimiento"))
    especiales = {}
    for tipo in TIPOS_ESPECIALES:
        grupo = [e for e in sp if e["tipo"] == tipo]
        if grupo:
            especiales[tipo] = (sum(esta_libre(e) for e in grupo), len(grupo))
    return {"espera": espera, "total": len(base), "libres": libres, "ocupados": len(base) - libres,
            "pct": round((len(base) - libres) / len(base) * 100) if base else 0,
            "llena": bool(base) and libres == 0 and not espera, "especiales": especiales,
            "mantenimiento": en_mant, "cerrada": en_mant == len(sp) and en_mant > 0,
            "reservados": sum(1 for e in sp if e.get("reserva"))}


def resumen_general(espacios):
    autos = [e for e in espacios if e["tipo"] == "normal" and not e.get("mantenimiento")]
    motos = [e for e in espacios if e["tipo"] == "moto" and not e.get("mantenimiento")]
    ocupados = sum(not esta_libre(e) for e in autos)
    moto_libres = sum(esta_libre(e) for e in motos)
    libres_por_zona = {}
    for e in autos:
        libres_por_zona[e["zona"]] = libres_por_zona.get(e["zona"], 0) + esta_libre(e)

    def libres_de(tipo):
        return sum(esta_libre(e) for e in espacios if e["tipo"] == tipo)

    return {
        "total": len(autos), "ocupados": ocupados, "libres": len(autos) - ocupados,
        "pct": round(ocupados / len(autos) * 100) if autos else 0,
        "lleno": bool(autos) and ocupados == len(autos),
        "moto_total": len(motos), "moto_libres": moto_libres, "moto_lleno": bool(motos) and moto_libres == 0,
        "discapacidad_libres": libres_de("discapacidad"), "embarazada_libres": libres_de("embarazada"),
        "espera_libres": libres_de("espera"),
        "reservados": sum(1 for e in espacios if e.get("reserva")),
        "mantenimiento": sum(1 for e in espacios if e.get("mantenimiento")),
        "libres_por_zona": libres_por_zona,
    }


def zonas_llenas(espacios):
    return {z for z in ZONAS if z != ZONA_ESPERA and resumen_zona(espacios, z)["llena"]}
