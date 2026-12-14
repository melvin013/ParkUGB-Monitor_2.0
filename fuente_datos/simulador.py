"""Simulador de sensores. Se puede reemplazar por una fuente real que devuelva el mismo formato de espacios."""
import random

from datos.config import ORDEN_TIPOS, ZONAS

PROB_INICIAL = {"normal": 0.55, "moto": 0.5, "discapacidad": 0.2, "embarazada": 0.25, "espera": 0.25}


def crear_espacios():
    """Crea todos los espacios: {id, zona, tipo, ocupado, reserva, mantenimiento}."""
    espacios = []
    for zona, cfg in ZONAS.items():
        n = 0
        for tipo in ORDEN_TIPOS:
            for _ in range(cfg["cupos"].get(tipo, 0)):
                n += 1
                espacios.append({"id": f"{zona}{n:03d}", "zona": zona, "tipo": tipo,
                                 "ocupado": random.random() < PROB_INICIAL[tipo],
                                 "reserva": None, "mantenimiento": None})
    return espacios


def _libre_de_marcas(e):
    return not e.get("mantenimiento") and not e.get("reserva")


def simular_paso(espacios, prob_llenar, cambios=5, rng=random):
    """Cambia el estado de algunos espacios. No toca espacios reservados ni en mantenimiento."""
    generales = [e for e in espacios if e["tipo"] in ("normal", "moto") and _libre_de_marcas(e)]
    cambiados = set()
    for _ in range(cambios):
        llenar = rng.random() < prob_llenar
        candidatos = [e for e in generales if e["ocupado"] != llenar and e["id"] not in cambiados]
        if candidatos:
            e = rng.choice(candidatos)
            e["ocupado"] = llenar
            cambiados.add(e["id"])
    if rng.random() < 0.15:
        especiales = [e for e in espacios if e["tipo"] in ("discapacidad", "embarazada") and _libre_de_marcas(e)]
        if especiales:
            e = rng.choice(especiales)
            e["ocupado"] = not e["ocupado"]
