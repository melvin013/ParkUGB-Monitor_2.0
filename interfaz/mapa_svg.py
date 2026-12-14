"""Mapa ilustrado del campus (SVG visto desde arriba): parqueos con espacios numerados que cambian de color en vivo."""
from functools import lru_cache
from html import escape

from datos import mapa
from datos.config import AMARILLO, LUGARES_BUSES, MINUTOS_ABORDAJE, ROJO, VERDE
from interfaz.iconos import icono, simbolos
from logica import excursiones as exc
from logica.ocupacion import color_por_pct, resumen_zona

MORADO, CIAN, ROSA = "#8b5cf6", "#06b6d4", "#ec4899"


# ---------- piezas de dibujo ----------
def _arbol(x, y, r=11):
    return (f'<ellipse cx="{x + 3}" cy="{y + 5}" rx="{r}" ry="{r * .8:.1f}" fill="#000" opacity=".18"/>'
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="#2a9150"/><circle cx="{x - r * .3:.1f}" cy="{y - r * .3:.1f}" r="{r * .55:.1f}" fill="#4cc46c"/>')


def _arboles(puntos, r=11):
    return "".join(_arbol(x, y, r) for x, y in puntos)


def _fila(x1, y1, x2, y2, n):
    return [(x1 + (x2 - x1) * i / (n - 1), y1 + (y2 - y1) * i / (n - 1)) for i in range(n)]


def _edificio(x, y, w, h, color, nombre, solares=False):
    out = (f'<rect x="{x + 7}" y="{y + 9}" width="{w}" height="{h}" rx="6" fill="#000" opacity=".22"/>'
           f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{color}" stroke="#0f172a" stroke-opacity=".35" stroke-width="2"/>'
           f'<rect x="{x + 9}" y="{y + 9}" width="{w - 18}" height="{h - 18}" rx="4" fill="#fff" fill-opacity=".14"/>')
    if solares:
        for i in range(6):
            for j in range(2):
                out += f'<rect x="{x + 18 + i * 34}" y="{y + 16 + j * 24}" width="30" height="20" fill="#1e3a8a" stroke="#93c5fd" stroke-width="1"/>'
    for i in range(3):
        out += f'<rect x="{x + w - 30 - i * 24}" y="{y + h - 28}" width="16" height="14" rx="2" fill="#e2e8f0" opacity=".85"/>'
    return out + (f'<text x="{x + w / 2}" y="{y + h / 2 + 7}" text-anchor="middle" font-size="19" font-weight="800" fill="#fff" '
                  f'stroke="#0f172a" stroke-opacity=".5" stroke-width="3" paint-order="stroke">{escape(nombre)}</text>')


def _calle(x, y, w, h, vertical=False):
    linea = (f'<line x1="{x + w / 2}" y1="{y}" x2="{x + w / 2}" y2="{y + h}"' if vertical
             else f'<line x1="{x}" y1="{y + h / 2}" x2="{x + w}" y2="{y + h / 2}"')
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#474d58"/>'
            f'{linea} stroke="#f5c542" stroke-width="3" stroke-dasharray="16 12"/>')


def _cebra(x, y, vertical=True):
    return "".join((f'<rect x="{x + i * 9}" y="{y}" width="5" height="26" fill="#fff" opacity=".9"/>' if vertical else
                    f'<rect x="{x}" y="{y + i * 9}" width="26" height="5" fill="#fff" opacity=".9"/>') for i in range(6))


@lru_cache(maxsize=1)
def _escena():
    """Todo lo que no cambia: terreno, calles, edificios, jardines y asfalto de los parqueos."""
    s = ['<rect x="-900" y="-600" width="3400" height="2200" fill="#d6e2c8"/>']
    # jardín superior derecho y arbolado
    s.append('<rect x="880" y="20" width="530" height="280" rx="24" fill="#b8d7a2"/>')
    s.append(_arboles([(910 + i * 52, 50) for i in range(10)] + [(910 + i * 52, 275) for i in range(10)], 12))
    s.append(_arboles([(1000, 215), (1180, 130), (1300, 200), (1350, 110)], 14))
    # calles principales
    s.append(_calle(800, -300, 50, 1400, vertical=True))
    s.append(_calle(480, 235, 320, 60))
    s.append(_calle(850, 670, 650, 50))
    s.append(_calle(-300, 905, 2100, 60))
    s.append(_calle(1450, -300, 50, 1400, vertical=True))
    s.append('<text x="1475" y="560" text-anchor="middle" font-size="15" font-weight="700" fill="#e2e8f0" '
             'transform="rotate(-90 1475 560)">CALLE PRINCIPAL</text>')
    s.append('<text x="825" y="800" text-anchor="middle" font-size="13" font-weight="700" fill="#e2e8f0" '
             'transform="rotate(-90 825 800)">AV. OLOMEGA</text>')
    s.append(_cebra(800, 497, False))
    # asfalto de los parqueos
    for x, y, w, h in [(30, 30, 450, 490), (205, 545, 595, 345), (885, 495, 390, 165), (885, 725, 390, 170)]:
        s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="22" fill="#626975" stroke="#8d95a3" stroke-width="3"/>')
    # parqueo en U: jardín central con árboles
    s.append('<rect x="100" y="232" width="360" height="52" rx="26" fill="#3f9d4f" stroke="#2c7a3a" stroke-width="3"/>')
    s.append(_arboles(_fila(125, 258, 435, 258, 9), 12))
    s.append('<rect x="30" y="150" width="62" height="230" rx="30" fill="#3f9d4f" opacity=".0"/>')
    # cancha universitaria
    s.append('<rect x="20" y="545" width="170" height="345" rx="10" fill="#4fa65a" stroke="#fff" stroke-width="3"/>'
             '<rect x="32" y="557" width="146" height="321" fill="none" stroke="#fff" stroke-width="2.5" opacity=".9"/>'
             '<line x1="32" y1="717" x2="178" y2="717" stroke="#fff" stroke-width="2.5"/><circle cx="105" cy="717" r="26" fill="none" stroke="#fff" stroke-width="2.5"/>'
             '<rect x="62" y="557" width="86" height="34" fill="none" stroke="#fff" stroke-width="2.5"/><rect x="62" y="844" width="86" height="34" fill="none" stroke="#fff" stroke-width="2.5"/>'
             '<text x="105" y="650" text-anchor="middle" font-size="13" font-weight="800" fill="#fff">CANCHA</text>')
    # edificios
    s.append(_edificio(520, 30, 270, 185, "#2563eb", "Edificio Gerardo Barrios", solares=True))
    s.append(_edificio(520, 330, 270, 110, "#14b8a6", "Edificio de enfermería"))
    s.append(_edificio(890, 330, 390, 110, "#7c3aed", "Edificio Hugo Lindo"))
    s.append(_edificio(1295, 735, 135, 160, "#dc2626", "Auditorio"))
    s.append(_edificio(930, 70, 170, 90, "#ea580c", "Cafetería"))
    # pasillo techado (cruza la avenida)
    s.append('<rect x="500" y="455" width="820" height="30" rx="4" fill="#cfd3da" stroke="#98a0ad" stroke-width="2"/>'
             + "".join(f'<circle cx="{510 + i * 40}" cy="461" r="3.5" fill="#6b7280"/>' for i in range(21))
             + '<text x="660" y="479" font-size="11" font-weight="700" fill="#475569">PASILLO TECHADO</text>')
    # bahía de abordaje y buses sobre la calle principal (motos: solo dentro del campus)
    bx, bw = mapa.BAHIA_X, mapa.BAHIA_ANCHO
    s.append(f'<rect x="{bx}" y="{mapa.BUSES_Y - 10}" width="{bw + 2}" height="{mapa.ABORDAJE_Y + mapa.ABORDAJE_ALTO - mapa.BUSES_Y + 20}" rx="8" fill="#3b414c" '
             'stroke="#e2e8f0" stroke-width="2" stroke-dasharray="10 6"/>')
    s.append(f'<rect x="{bx + 3}" y="{mapa.ABORDAJE_Y}" width="{bw - 4}" height="{mapa.ABORDAJE_ALTO}" rx="6" fill="{VERDE}" fill-opacity=".32" stroke="{VERDE}" stroke-width="2"/>')
    s.append("".join(f'<path d="M{bx + 10} {mapa.ABORDAJE_Y + 16 + i * 24} l10 9 l10 -9" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" opacity=".9"/>' for i in range(3)))
    # árboles de relleno
    s.append(_arboles([(60, 510)], 11))
    s.append(_arboles([(560, 500), (700, 505), (840, 505)], 10))
    return "".join(s)


# ---------- espacios ----------
def color_espacio(e):
    """Color de un espacio según su estado (el mismo código de colores que el resto del panel)."""
    if e.get("mantenimiento"):
        return AMARILLO
    if e["ocupado"]:
        return ROJO
    if e.get("reserva"):
        return MORADO
    return {"discapacidad": CIAN, "embarazada": ROSA, "espera": AMARILLO}.get(e["tipo"], VERDE)


def _estado_texto(e):
    if e.get("mantenimiento"):
        return f'en {e["mantenimiento"].lower()}'
    return "ocupado" if e["ocupado"] else "reservado para visita" if e.get("reserva") else "libre"


def _auto(x, y, w, h, frente):
    """Auto visto desde arriba (cuerpo, parabrisas y vidrio trasero)."""
    cx, cw, ch = x + w / 2, w - 6, h - 6
    top, fr = y + 3, frente == "arriba"
    vidrio_f = top + (3 if fr else ch - 10)
    vidrio_t = top + (ch - 7 if fr else 2)
    return (f'<rect x="{cx - cw / 2 + 1.5}" y="{top + 2}" width="{cw}" height="{ch}" rx="5" fill="#000" opacity=".25"/>'
            f'<rect x="{cx - cw / 2}" y="{top}" width="{cw}" height="{ch}" rx="5" fill="{ROJO}" stroke="#fff" stroke-width=".8"/>'
            f'<rect x="{cx - cw / 2 + 2}" y="{vidrio_f}" width="{cw - 4}" height="7" rx="2" fill="#1e293b" opacity=".85"/>'
            f'<rect x="{cx - cw / 2 + 2}" y="{vidrio_t}" width="{cw - 4}" height="5" rx="2" fill="#1e293b" opacity=".7"/>')


def _moto(x, y, w, h):
    cx = x + w / 2
    return (f'<rect x="{cx - 2.2}" y="{y + 3}" width="4.4" height="{h - 6}" rx="2.2" fill="{ROJO}" stroke="#fff" stroke-width=".6"/>'
            f'<line x1="{cx - 4}" y1="{y + 6}" x2="{cx + 4}" y2="{y + 6}" stroke="#fff" stroke-width="1.4"/>')


def _espacio(e, p, con_numero):
    x, y, w, h = p["x"] - p["w"] / 2, p["y"] - p["h"] / 2, p["w"], p["h"]
    color, moto = color_espacio(e), e["tipo"] == "moto"
    libre = not e["ocupado"]
    relleno = f'fill="{color}" fill-opacity="{.55 if libre else .25}"'
    if e.get("mantenimiento"):
        relleno = 'fill="url(#rayas)"'
    out = (f'<g><rect x="{x}" y="{y}" width="{w}" height="{h}" {relleno} stroke="#fff" stroke-opacity=".85" stroke-width="1.2">'
           f'<title>{mapa.codigo(e["id"])} · {_estado_texto(e)}</title></rect>')
    if e["ocupado"] and not e.get("mantenimiento"):
        out += _moto(x, y, w, h) if moto else _auto(x, y, w, h, p["frente"])
    elif e.get("reserva") and not e.get("mantenimiento"):
        out += f'<use href="#i-reserva" x="{p["x"] - 8}" y="{p["y"] - 11}" width="16" height="16"/>'
    elif e["tipo"] == "discapacidad":
        out += f'<use href="#i-accesible" x="{p["x"] - 8}" y="{p["y"] - 11}" width="16" height="16"/>'
    elif e["tipo"] == "embarazada":
        out += f'<use href="#i-embarazada" x="{p["x"] - 8}" y="{p["y"] - 11}" width="16" height="16"/>'
    if con_numero:
        tam = round(w * .36, 1) if not moto else 4.8
        out += (f'<text x="{p["x"]}" y="{y + h - 2.5 if not moto else y + h - 1}" text-anchor="middle" font-size="{tam}" font-weight="800" '
                f'fill="#fff" stroke="#0f172a" stroke-width="1.6" paint-order="stroke" pointer-events="none">{e["id"][1:]}</text>')
    return out + "</g>"


def _recintos_y_rotulos(espacios):
    out = []
    for zona in mapa.BLOQUES:
        r = resumen_zona(espacios, zona)
        color = AMARILLO if r["cerrada"] or r["espera"] else color_por_pct(r["pct"])
        x, y, w, h = mapa.recinto(zona)
        clase = ' class="llena"' if r["llena"] else ""
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="10" fill="{color}" fill-opacity=".1" '
                   f'stroke="{color}" stroke-width="3.5"{clase}/>')
    return out


def _rotulo(espacios, zona):
    x, y = mapa.ETIQUETAS[zona]
    r = resumen_zona(espacios, zona)
    estado = "EN MANTENIMIENTO" if r["cerrada"] else "LLENA" if r["llena"] else f'{r["libres"]} libres'
    color = AMARILLO if r["cerrada"] or r["espera"] else color_por_pct(r["pct"])
    titulo = f'{zona} · {mapa.NOMBRES_CORTOS[zona]}'
    ancho = max(len(titulo), len(estado)) * 10.5 + 26
    return (f'<g><rect x="{x - ancho / 2:.1f}" y="{y - 22}" width="{ancho:.1f}" height="46" rx="12" fill="#0b1b3f" fill-opacity=".92" '
            f'stroke="{color}" stroke-width="3"/><text x="{x}" y="{y - 3}" text-anchor="middle" font-size="16" font-weight="800" fill="#fff">'
            f'{escape(titulo)}</text><text x="{x}" y="{y + 16}" text-anchor="middle" font-size="15" font-weight="800" fill="{color}">{estado}</text></g>')


def _bus(x, y, w, h, estado):
    """Bus visto desde arriba. 'presente' = ya está en la calle; 'reservado' = excursión de hoy, aún no llega."""
    presente = estado == "presente"
    cx = x + w / 2
    cuerpo = '#ffd166' if presente else AMARILLO
    op = 1 if presente else .38
    return (f'<g opacity="{op}"><rect x="{cx - 12 + 1.5}" y="{y + 1.5}" width="24" height="{h}" rx="6" fill="#000" opacity=".25"/>'
            f'<rect x="{cx - 12}" y="{y}" width="24" height="{h}" rx="6" fill="{cuerpo}" stroke="#fff" stroke-width="1"/>'
            f'<rect x="{cx - 9}" y="{y + 4}" width="18" height="8" rx="2" fill="#1e293b" opacity=".9"/>'
            + "".join(f'<rect x="{cx - 8}" y="{y + 17 + i * 12}" width="16" height="8" rx="1.5" fill="#fff" opacity=".55"/>' for i in range((h - 26) // 12))
            + f'<rect x="{cx - 9}" y="{y + h - 8}" width="18" height="5" rx="2" fill="#1e293b" opacity=".75"/></g>')


def _calle_buses(lugares):
    """Los lugares para buses de la calle: libres (rayas punteadas), reservados o con el bus presente."""
    out = []
    bx = mapa.BAHIA_X
    for i, b in enumerate(lugares):
        y = mapa.BUSES_Y + i * mapa.BUS_PASO
        if b is None:
            out.append(f'<rect x="{bx + 3}" y="{y}" width="{mapa.BAHIA_ANCHO - 4}" height="{mapa.BUS_LARGO}" rx="6" fill="#fff" fill-opacity=".06" '
                       f'stroke="#e2e8f0" stroke-opacity=".7" stroke-width="1.5" stroke-dasharray="6 5"><title>Lugar para bus {i + 1} · libre</title></rect>')
            continue
        texto = "bus en la calle" if b["estado"] == "presente" else "reservado para hoy"
        out.append(f'<g><rect x="{bx + 3}" y="{y}" width="{mapa.BAHIA_ANCHO - 4}" height="{mapa.BUS_LARGO}" rx="6" fill="{AMARILLO}" fill-opacity=".18" '
                   f'stroke="{AMARILLO}" stroke-width="2"><title>Bus {i + 1} · {escape(b["destino"])} · {texto} · salida {b["salida"]}</title></rect>'
                   + _bus(bx + 3, y, mapa.BAHIA_ANCHO - 4, mapa.BUS_LARGO, b["estado"]) + '</g>')
    return "".join(out)


def _rotulo_calle(lugares):
    ocupados = sum(1 for b in lugares if b)
    presentes = sum(1 for b in lugares if b and b["estado"] == "presente")
    estado = "libre" if not ocupados else f"{presentes} bus{'es' if presentes != 1 else ''} en calle" if presentes else f"{ocupados} reservados hoy"
    color = AMARILLO if ocupados else VERDE
    x, y = 1330, 232
    ab_x, ab_y = 1330, mapa.ABORDAJE_Y + 46
    return (f'<g><rect x="{x - 66}" y="{y - 22}" width="132" height="46" rx="12" fill="#0b1b3f" fill-opacity=".92" stroke="{color}" stroke-width="3"/>'
            f'<text x="{x}" y="{y - 3}" text-anchor="middle" font-size="15" font-weight="800" fill="#fff">G · Buses</text>'
            f'<text x="{x}" y="{y + 16}" text-anchor="middle" font-size="13.5" font-weight="800" fill="{color}">{estado}</text></g>'
            f'<g><rect x="{ab_x - 64}" y="{ab_y - 22}" width="128" height="46" rx="12" fill="#0b1b3f" fill-opacity=".92" stroke="{VERDE}" stroke-width="3"/>'
            f'<text x="{ab_x}" y="{ab_y - 3}" text-anchor="middle" font-size="15" font-weight="800" fill="#fff">Abordaje</text>'
            f'<text x="{ab_x}" y="{ab_y + 16}" text-anchor="middle" font-size="13.5" font-weight="800" fill="{VERDE}">máx. {MINUTOS_ABORDAJE} min</text></g>')


DEFS = ('<defs>' + simbolos(("accesible", "embarazada", "reserva")) + '<pattern id="rayas" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
        f'<rect width="8" height="8" fill="#3b2a05"/><rect width="4" height="8" fill="{AMARILLO}"/></pattern></defs>')


def html_mapa(espacios, zona=None, excursiones=(), ahora=None):
    """Mapa del campus. Con `zona` muestra solo esa zona ampliada, con el número de cada espacio;
    con la zona «G» amplía la calle de abordaje y buses. `excursiones` marca los buses de las excursiones de hoy."""
    from datetime import datetime
    pos = mapa.posiciones()
    lugares = exc.buses_en_calle(list(excursiones), ahora or datetime.now())
    calle = zona == mapa.ZONA_CALLE
    x, y, w, h = mapa.VISTA_CALLE if calle else mapa.vista_zona(zona) if zona else (0, 0, mapa.ANCHO, mapa.ALTO)
    capas = [_escena()] + _recintos_y_rotulos(espacios)
    capas += [_espacio(e, pos[e["id"]], bool(zona) and not calle) for e in espacios if e["id"] in pos]
    capas.append(_calle_buses(lugares))
    if not zona:
        capas += [_rotulo(espacios, z) for z in mapa.BLOQUES]
    if not zona or calle:
        capas.append(_rotulo_calle(lugares))
    if calle:
        ocupados = sum(1 for b in lugares if b)
        titulo = f'{icono("lupa", 22)} {mapa.NOMBRE_CALLE} · ampliada'
        ayuda = (f'{ocupados} de {LUGARES_BUSES} lugares para buses con excursión hoy · abordaje de Uber y taxi: máximo {MINUTOS_ABORDAJE} min · '
                 'elija «Todo el campus» para volver')
    elif zona:
        r = resumen_zona(espacios, zona)
        titulo = f'{icono("lupa", 22)} Zona {zona} ampliada · {mapa.NOMBRES_CORTOS[zona]}'
        ayuda = f'{r["libres"]} libres de {r["total"]} · cada espacio muestra su número · elija «Todo el campus» para volver'
    else:
        titulo, ayuda = f'{icono("mapa", 22)} Mapa del campus · en vivo', "Elija una zona para ampliarla y ver cada espacio numerado"
    return (f'<div class="mapa-card"><div class="mapa-head"><strong>{titulo}</strong><span>{ayuda}</span></div>'
            f'<svg viewBox="{x} {y} {w} {h}" class="mapa" role="img" aria-label="Mapa ilustrado de los parqueos de la UGB">{DEFS}'
            + "".join(capas) + '</svg><div class="mapa-credito">Esquema ilustrado basado en la distribución real del campus UGB (no está a escala).</div></div>')
