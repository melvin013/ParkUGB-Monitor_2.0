"""Análisis de tendencias del parqueo: pronóstico por zona, índice de recomendación y observaciones.

No usa modelos de inteligencia artificial: es estadística sencilla (regresión lineal por mínimos cuadrados sobre las
últimas muestras de espacios libres) más reglas de decisión. Todo se calcula con los datos en vivo del sistema.
"""
from datos.config import ZONAS
from logica.ocupacion import resumen_zona

MIN_MUESTRAS = 8          # muestras necesarias para estimar una tendencia
MIN_SEGUNDOS = 20         # y tiempo mínimo que deben abarcar
UMBRAL_RITMO = 0.6        # espacios por minuto: por debajo de esto se considera estable
HORIZONTE_MAX = 120       # no se anuncian predicciones a más de 2 horas


def tomar_muestra(espacios, ahora):
    """Una muestra: (instante, {zona: espacios libres}) de las zonas de autos."""
    return ahora, {z: resumen_zona(espacios, z)["libres"] for z in ZONAS if ZONAS[z]["vehiculo"] == "carro"}


def _regresion(puntos):
    """Pendiente y R² de la recta que mejor ajusta los puntos (x, y)."""
    n = len(puntos)
    mx, my = sum(p[0] for p in puntos) / n, sum(p[1] for p in puntos) / n
    sxx = sum((x - mx) ** 2 for x, _ in puntos)
    syy = sum((y - my) ** 2 for _, y in puntos)
    if sxx == 0:
        return 0.0, 0.0
    sxy = sum((x - mx) * (y - my) for x, y in puntos)
    r2 = (sxy * sxy) / (sxx * syy) if syy else 1.0
    return sxy / sxx, r2


def pronostico(muestras, zona, libres_ahora):
    """Tendencia de una zona: {'tendencia', 'ritmo' (espacios/min, + si se libera), 'minutos_lleno', 'ajuste' (0-100)}."""
    base = {"tendencia": "sin datos", "ritmo": 0.0, "minutos_lleno": None, "ajuste": 0}
    puntos = [((t - muestras[0][0]) / 60, d[zona]) for t, d in muestras if zona in d]
    if len(puntos) < MIN_MUESTRAS or (muestras[-1][0] - muestras[0][0]) < MIN_SEGUNDOS:
        return base
    pendiente, r2 = _regresion(puntos)
    base.update(ritmo=round(pendiente, 1), ajuste=round(r2 * 100))
    if abs(pendiente) < UMBRAL_RITMO:
        base["tendencia"] = "estable"
    elif pendiente < 0:
        base["tendencia"] = "llenándose"
        minutos = libres_ahora / -pendiente
        base["minutos_lleno"] = max(1, round(minutos)) if libres_ahora > 0 and minutos <= HORIZONTE_MAX else None
    else:
        base["tendencia"] = "liberándose"
    return base


def pronosticos(espacios, muestras):
    return {z: pronostico(muestras, z, resumen_zona(espacios, z)["libres"]) for z in ZONAS if ZONAS[z]["vehiculo"] == "carro"}


def indice(espacios, zona, p):
    """Índice de recomendación 0-100: más espacios libres es mejor; si la zona se está llenando rápido, baja."""
    r = resumen_zona(espacios, zona)
    if r["libres"] == 0 or r["cerrada"]:
        return 0
    puntos = 60 * (r["libres"] / r["total"]) + 25 * min(r["libres"], 60) / 60
    if p["tendencia"] == "liberándose":
        puntos += 15
    elif p["tendencia"] == "llenándose":
        puntos -= 20 if p["minutos_lleno"] is not None and p["minutos_lleno"] <= 10 else 8
    return max(1, min(100, round(puntos)))                 # con espacios libres nunca baja de 1


def recomendar(espacios, muestras):
    """Mejor zona de autos ahora: {'zona', 'indice', 'libres', 'motivo'} o None si no queda ninguna."""
    pron = pronosticos(espacios, muestras)
    ranking = sorted(((indice(espacios, z, p), z) for z, p in pron.items()), reverse=True)
    if not ranking or ranking[0][0] == 0:
        return None
    puntaje, z = ranking[0]
    libres, p = resumen_zona(espacios, z)["libres"], pron[z]
    motivo = f"{libres} {'espacio libre' if libres == 1 else 'espacios libres'}"
    if p["tendencia"] == "liberándose":
        motivo += " y se están liberando más"
    elif p["tendencia"] == "estable":
        motivo += " y con ocupación estable"
    elif p["tendencia"] == "llenándose":
        motivo += f", aunque se está llenando (~{p['ritmo'] * -1:.0f} por minuto)"
    return {"zona": z, "indice": puntaje, "libres": libres, "motivo": motivo}


def _libres(n):
    return f"{n} {'libre' if n == 1 else 'libres'}"


def frase_pronostico(zona, p, libres):
    nombre = f"La zona {zona} ({ZONAS[zona]['nombre']})"
    if p["tendencia"] == "sin datos":
        return f"{nombre} tiene {_libres(libres)}. Aún estoy recopilando datos para estimar su tendencia; pregúntame en un minuto."
    if libres == 0:
        return f"{nombre} ya está llena."
    if p["tendencia"] == "llenándose":
        cuando = f" y se llenaría en ~{p['minutos_lleno']} min si sigue así" if p["minutos_lleno"] else ""
        return f"{nombre} se está llenando a ~{abs(p['ritmo']):.0f} espacios por minuto{cuando}. Ahora tiene {_libres(libres)}."
    if p["tendencia"] == "liberándose":
        return f"{nombre} se está liberando a ~{p['ritmo']:.0f} espacios por minuto. Ahora tiene {_libres(libres)}."
    return f"{nombre} está estable: {_libres(libres)} y casi sin cambios."


def observaciones(espacios, muestras, pico=None):
    """Lista de frases cortas con lo más relevante en este momento."""
    pron, out = pronosticos(espacios, muestras), []
    rec = recomendar(espacios, muestras)
    if rec:
        out.append(f"Mejor opción ahora: zona {rec['zona']} ({rec['motivo']}).")
    else:
        out.append("No quedan espacios generales de autos: use la zona de espera.")
    rapidas = sorted(((p["minutos_lleno"], z) for z, p in pron.items() if p["minutos_lleno"] and p["minutos_lleno"] <= 30))
    out += [f"La zona {z} podría llenarse en ~{m} min." for m, z in rapidas[:2]]
    out += [f"La zona {z} se está liberando." for z, p in pron.items() if p["tendencia"] == "liberándose"][:1]
    if pico:
        out.append(f"Según el historial, la hora pico suele ser las {pico[0]:02d}:00 (~{pico[1]:.0f}% de ocupación).")
    return out
