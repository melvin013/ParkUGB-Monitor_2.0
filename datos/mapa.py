"""Mapa ilustrado del campus UGB: dónde queda cada zona y cada espacio numerado (A-001, A-002…).

Es un diseño esquemático, visto desde arriba, inspirado en la distribución real del campus: el parqueo en U junto al
Edificio Gerardo Barrios (zona C), el de Hugo Lindo (B), el del Auditorio (A) y el terreno amplio junto a la cancha, que
es el parqueo del Edificio de enfermería (E) y también aloja las motocicletas (D) y la zona de espera (F).
Cada zona se define con "bloques" (x, y, ancho, cantidad): los espacios se acomodan en filas, de dos en dos, con su pasillo.
Para mover o agrandar una zona basta con cambiar su bloque aquí; el dibujo, la numeración y la ampliación se recalculan solos.
"""
from datos.config import ZONAS

ANCHO, ALTO = 1500, 1000
SW, SH, PASILLO = 18, 30, 26        # espacio de auto: ancho, largo y pasillo entre pares de filas
MW, MH = 10, 20                     # espacio de moto
RELACION_ZOOM = 1.55                # proporción (ancho/alto) de la vista ampliada

# zona -> [(x, y, ancho_disponible, cantidad)]
BLOQUES = {
    "A": [(910, 745, 340, 40)],
    "B": [(910, 520, 340, 50)],
    "C": [(110, 70, 340, 60), (110, 296, 340, 90)],      # dos hileras alrededor del jardín central
    "D": [(630, 575, 150, 30)],
    "E": [(235, 575, 360, 100)],
    "F": [(235, 805, 360, 40)],
}
# Rótulo de cada zona sobre el mapa (centro)
ETIQUETAS = {"A": (1075, 722), "B": (1075, 497), "C": (265, 36), "D": (705, 650), "E": (705, 745), "F": (705, 835)}
NOMBRES_CORTOS = {"A": "Auditorio", "B": "Hugo Lindo", "C": "Gerardo Barrios", "D": "Motos", "E": "Enfermería", "F": "Espera"}


def total_zona(zona):
    return sum(ZONAS[zona]["cupos"].values())


def codigo(espacio_id):
    """'C017' -> 'C-017': así se nombra cada espacio en pantalla."""
    return f"{espacio_id[0]}-{espacio_id[1:]}"


def _bloque(x, y, ancho, n, sw, sh):
    """Acomoda n espacios en filas de izquierda a derecha, de arriba abajo; filas en pares espalda con espalda."""
    cols = max(1, int(ancho // sw))
    out = []
    for i in range(n):
        fila, col = divmod(i, cols)
        grupo, dentro = divmod(fila, 2)
        cy = y + grupo * (2 * sh + PASILLO) + dentro * sh
        # frente = hacia dónde mira el vehículo estacionado: de cara a la pared del par de filas
        out.append((x + col * sw + sw / 2, cy + sh / 2, "abajo" if dentro == 0 else "arriba"))
    return out


_CACHE = {}


def posiciones():
    """{id: {x, y, w, h, frente, zona}} con el centro de cada espacio. Se calcula una sola vez."""
    if _CACHE:
        return _CACHE
    for zona, bloques in BLOQUES.items():
        moto = ZONAS[zona]["vehiculo"] == "moto"
        sw, sh = (MW, MH) if moto else (SW, SH)
        numero = 0
        for x, y, ancho, n in bloques:
            for cx, cy, frente in _bloque(x, y, ancho, n, sw, sh):
                numero += 1
                _CACHE[f"{zona}{numero:03d}"] = {"x": cx, "y": cy, "w": sw, "h": sh, "frente": frente, "zona": zona}
        assert numero == total_zona(zona), f"zona {zona}: el mapa tiene {numero} espacios y la configuración {total_zona(zona)}"
    return _CACHE


def recinto(zona, margen=9):
    """Rectángulo (x, y, ancho, alto) que rodea todos los espacios de una zona."""
    ps = [p for p in posiciones().values() if p["zona"] == zona]
    x1, x2 = min(p["x"] - p["w"] / 2 for p in ps), max(p["x"] + p["w"] / 2 for p in ps)
    y1, y2 = min(p["y"] - p["h"] / 2 for p in ps), max(p["y"] + p["h"] / 2 for p in ps)
    return x1 - margen, y1 - margen, x2 - x1 + 2 * margen, y2 - y1 + 2 * margen


def vista_zona(zona):
    """Vista ampliada de una zona: (x, y, ancho, alto) con la proporción de la pantalla."""
    x, y, w, h = recinto(zona, margen=34)
    if w / h < RELACION_ZOOM:
        nuevo = h * RELACION_ZOOM
        x, w = x - (nuevo - w) / 2, nuevo
    else:
        nuevo = w / RELACION_ZOOM
        y, h = y - (nuevo - h) / 2, nuevo
    return round(x, 1), round(y, 1), round(w, 1), round(h, 1)


# Calle de abordaje y buses (calle principal, al borde derecho del campus). No es un parqueo con sensores:
# tiene lugares para buses (según las excursiones registradas) y una bahía para que Uber o taxi dejen a los estudiantes.
ZONA_CALLE = "G"
NOMBRE_CALLE = "Calle de abordaje y buses"
BAHIA_X, BAHIA_ANCHO = 1414, 36
BUSES_Y, BUS_LARGO, BUS_PASO = 120, 70, 76          # lugar i: y = BUSES_Y + i * BUS_PASO
ABORDAJE_Y, ABORDAJE_ALTO = 360, 92
VISTA_CALLE = (940, 90, 560, 361)                    # vista ampliada (proporción 1,55)
