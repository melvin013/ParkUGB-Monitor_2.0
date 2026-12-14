"""Iconos propios de ParkUGB: mismo estilo que Gerardo Bot (formas redondeadas y planas, azul, morado, menta y ámbar).

Reemplazan a los emojis del sistema. Se dibujan en SVG, así se ven igual en cualquier computadora o teléfono.
Las piezas que usan `currentColor` toman el color del texto donde se coloquen (rojo si está ocupado, verde si está libre…).
"""
from functools import lru_cache
from urllib.parse import quote

AZUL, MORADO, MARINO, MENTA, AMBAR, ROJO, ROSA, CIAN, VERDE = (
    "#1f2fd1", "#6d3ff0", "#14213d", "#4ff0b8", "#f5a60a", "#f2406a", "#ec4899", "#06b6d4", "#10c98a")

_TICKET = ('<path d="M4 10a2 2 0 0 1 2-2h20a2 2 0 0 1 2 2v3.2a2.8 2.8 0 0 0 0 5.6V22a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-3.2a2.8 2.8 0 0 0 0-5.6z" '
           f'fill="{MORADO}"/><path d="M12 10.5v11" stroke="#fff" stroke-width="2" stroke-dasharray="2.4 2.4"/>'
           '<path d="M19.2 12.6l1.1 2.2 2.4.3-1.8 1.7.5 2.4-2.2-1.2-2.2 1.2.5-2.4-1.8-1.7 2.4-.3z" fill="#fff"/>')
_TILE = lambda c: f'<rect x="3" y="3" width="26" height="26" rx="8" fill="{c}"/>'  # noqa: E731

ICONOS = {
    # --- espacios del parqueo ---
    "auto": ('<path d="M4.500 20.500c0-2.300 1-3.800 2.800-4.700l1.900-5c.600-1.700 1.700-2.500 3.200-2.500h7.200c1.500 0 2.600.8 3.200 2.500l1.900 5c1.800.9 2.800 2.400 2.800 4.700v2.200c0 1-.8 1.800-1.800 1.800H6.300c-1 0-1.800-.8-1.800-1.800z" fill="currentColor"/>'
             '<path d="M11.200 11.200c.2-.5.5-.7 1-.7h7.600c.5 0 .8.2 1 .7l1.400 3.800H9.800z" fill="#fff" fill-opacity=".92"/>'
             '<circle cx="9.500" cy="20.500" r="1.800" fill="#ffd166"/><circle cx="22.500" cy="20.500" r="1.800" fill="#ffd166"/>'
             f'<rect x="6.500" y="24.500" width="5" height="3.500" rx="1.500" fill="{MARINO}"/><rect x="20.500" y="24.500" width="5" height="3.500" rx="1.500" fill="{MARINO}"/>'),
    "moto": (f'<circle cx="8" cy="22.500" r="4.200" fill="none" stroke="{MARINO}" stroke-width="2.600"/><circle cx="24" cy="22.500" r="4.200" fill="none" stroke="{MARINO}" stroke-width="2.600"/>'
             '<path d="M8 22.500l5-8h6.500l4.500 8" fill="none" stroke="currentColor" stroke-width="3.200" stroke-linecap="round" stroke-linejoin="round"/>'
             f'<path d="M10.500 12.500h6.500" stroke="{MARINO}" stroke-width="3" stroke-linecap="round"/>'
             f'<path d="M20 11h4l1.500 4" fill="none" stroke="{MARINO}" stroke-width="2.400" stroke-linecap="round" stroke-linejoin="round"/>'
             '<circle cx="25.500" cy="14.500" r="1.700" fill="#ffd166"/>'),
    "libre": '<path fill-rule="evenodd" d="M10 6h7.300a6.200 6.200 0 0 1 0 12.400H14.500V26H10zM14.500 10v4.400h2.600a2.200 2.200 0 0 0 0-4.400z" fill="currentColor"/>',
    "accesible": (_TILE(CIAN) + '<circle cx="14" cy="8.800" r="2.400" fill="#fff"/>'
                  '<path d="M14 12.400v6h6.200l2.800 5" fill="none" stroke="#fff" stroke-width="2.600" stroke-linecap="round" stroke-linejoin="round"/>'
                  '<path d="M12 14h4.800" stroke="#fff" stroke-width="2.400" stroke-linecap="round"/>'
                  '<path d="M11 17.800a5.600 5.600 0 1 0 8.200 7" fill="none" stroke="#fff" stroke-width="2.600" stroke-linecap="round"/>'),
    "embarazada": (_TILE(ROSA) + '<circle cx="14" cy="8.600" r="2.600" fill="#fff"/>'
                   '<rect x="11.200" y="12.400" width="5.600" height="9.800" rx="2.800" fill="#fff"/>'
                   '<circle cx="18.200" cy="18" r="4.600" fill="#fff"/>'
                   '<rect x="11.800" y="21.200" width="3.600" height="6.800" rx="1.800" fill="#fff"/><rect x="16.200" y="22.600" width="3.200" height="5.400" rx="1.600" fill="#fff"/>'),
    "cono": ('<path d="M16 4l6.500 19h-13z" fill="#f5a60a"/><path d="M13.200 12h5.600l1 3H12.200z" fill="#fff"/>'
             f'<rect x="5" y="23" width="22" height="5" rx="2.500" fill="{MARINO}"/>'),
    "reserva": _TICKET,
    # --- contacto de la universidad (menú lateral) ---
    "facebook": (_TILE("#1877f2") + '<path d="M17.600 25.500v-8h2.700l.5-3.300h-3.200v-2c0-.9.400-1.700 1.800-1.700h1.500V7.700c-.3 0-1.300-.2-2.400-.2-2.500 0-4.100 1.500-4.100 4.200v2.500H11.500v3.300h2.900v8z" fill="#fff"/>'),
    "telefono": (_TILE(VERDE) + '<path d="M11.200 8.500l2.200 3.600c.3.500.2 1.100-.2 1.500l-1.100 1.100c1.100 2.200 2.800 3.900 5 5l1.100-1.100c.4-.4 1-.5 1.500-.2l3.600 2.200c.5.300.7.900.4 1.400-.8 1.600-2.200 2.400-3.900 2.100-5.600-1-10.100-5.500-11.100-11.100-.3-1.700.5-3.100 2.100-3.900.500-.3 1.100-.1 1.400.4z" fill="#fff"/>'),
    "bus": (_TILE(AMBAR) + '<rect x="8" y="8" width="16" height="14" rx="3" fill="#fff"/><rect x="10" y="10" width="12" height="5" rx="1" fill="'+AMBAR+'"/>'
            '<rect x="8" y="17" width="16" height="2" fill="'+AMBAR+'"/><circle cx="12" cy="22" r="2" fill="'+MARINO+'"/><circle cx="20" cy="22" r="2" fill="'+MARINO+'"/>'
            '<rect x="10" y="24" width="3" height="3" rx="1" fill="#fff"/><rect x="19" y="24" width="3" height="3" rx="1" fill="#fff"/>'),
    "ubicacion": (_TILE(ROJO) + '<path d="M16 7.500c-3.600 0-6 2.600-6 5.800 0 4.200 6 10.200 6 10.200s6-6 6-10.200c0-3.200-2.400-5.800-6-5.800z" fill="#fff"/>'
                  f'<circle cx="16" cy="13.300" r="2.300" fill="{ROJO}"/>'),
    "web": (_TILE(MORADO) + '<circle cx="16" cy="16" r="8" fill="none" stroke="#fff" stroke-width="2"/>'
            '<ellipse cx="16" cy="16" rx="3.600" ry="8" fill="none" stroke="#fff" stroke-width="2"/><path d="M8 16h16" stroke="#fff" stroke-width="2"/>'),
    # --- avisos ---
    "alerta": ('<path d="M8 22a8 8 0 0 1 16 0z" fill="#f2406a"/>'
               f'<rect x="6" y="22" width="20" height="5" rx="2.500" fill="{MARINO}"/>'
               '<path d="M16 4.500v3M6.500 9l2.100 2.100M25.500 9l-2.100 2.100" stroke="#f5a60a" stroke-width="2.400" stroke-linecap="round"/>'
               '<path d="M12 19.500a4.200 4.200 0 0 1 3-3.600" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round"/>'),
    "ok": '<circle cx="16" cy="16" r="13" fill="#10c98a"/><path d="M9.500 16.500l4.500 4.500 8.500-9" stroke="#fff" stroke-width="3.200" fill="none" stroke-linecap="round" stroke-linejoin="round"/>',
    "cancelar": '<circle cx="16" cy="16" r="13" fill="#f2406a"/><path d="M11 11l10 10M21 11L11 21" stroke="#fff" stroke-width="3.200" stroke-linecap="round"/>',
    # --- menú y secciones ---
    "panel": (_TILE(AZUL) + f'<rect x="8" y="16" width="4" height="9" rx="1.500" fill="{MENTA}"/><rect x="14" y="9" width="4" height="16" rx="1.500" fill="#fff"/>'
              f'<rect x="20" y="13" width="4" height="12" rx="1.500" fill="{AMBAR}"/>'),
    "vigilante": (f'<path d="M16 3l10 3.500v8c0 6.200-4.200 11.200-10 13.500C10.200 25.700 6 20.700 6 14.500v-8z" fill="{AZUL}"/>'
                  f'<path d="M11.500 15l3.500 3.500 6-7" stroke="{MENTA}" stroke-width="3" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'),
    "historial": (_TILE(MORADO) + f'<path d="M7.500 21.500l5-6 4 3.500 7-9" stroke="{MENTA}" stroke-width="3" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
                  '<circle cx="23.500" cy="10" r="2" fill="#fff"/>'),
    "usuarios": (f'<circle cx="12" cy="11" r="4.500" fill="{AZUL}"/><path d="M3.500 25c0-4.700 3.800-7.500 8.500-7.500s8.500 2.800 8.500 7.500z" fill="{AZUL}"/>'
                 f'<circle cx="22.500" cy="12" r="3.800" fill="{MORADO}"/><path d="M17.500 24.500c.3-3.600 2.600-5.700 5.700-5.700 3.300 0 5.800 2.100 5.800 5.700z" fill="{MORADO}"/>'),
    "usuario": f'<circle cx="16" cy="11" r="5.500" fill="{AZUL}"/><path d="M5.500 27c0-5.700 4.600-9 10.500-9s10.500 3.300 10.500 9z" fill="{AZUL}"/>',
    "bot": (f'<rect x="4" y="8" width="24" height="20" rx="8" fill="{AZUL}"/><rect x="7.500" y="11.500" width="17" height="12.500" rx="4.500" fill="#101727"/>'
            f'<ellipse cx="12.500" cy="16.500" rx="2" ry="2.600" fill="{MENTA}"/><ellipse cx="19.500" cy="16.500" rx="2" ry="2.600" fill="{MENTA}"/>'
            f'<path d="M13 20.500c1.800 1.500 4.200 1.500 6 0" stroke="{MENTA}" stroke-width="1.600" fill="none" stroke-linecap="round"/>'
            f'<path d="M3 9.500L16 4.500l13 5-13 4.200z" fill="{MARINO}"/><path d="M25 10.800v5" stroke="{AMBAR}" stroke-width="1.800" stroke-linecap="round"/>'),
    "sonido": (f'<path d="M4 12h5l7-6v20l-7-6H4z" fill="{AZUL}"/>'
               f'<path d="M20.500 11.500a6 6 0 0 1 0 9M24 8a11 11 0 0 1 0 16" stroke="{MENTA}" stroke-width="2.800" fill="none" stroke-linecap="round"/>'),
    "salir": (f'<rect x="5" y="4" width="14" height="24" rx="3.500" fill="{MORADO}"/><circle cx="15.500" cy="16" r="1.400" fill="#fff"/>'
              f'<path d="M20 16h8.500M25 12.500l3.500 3.500-3.500 3.500" stroke="{ROJO}" stroke-width="3" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'),
    "volver": f'<circle cx="16" cy="16" r="13" fill="{MORADO}"/><path d="M19 9.500l-6.500 6.500 6.500 6.500" stroke="#fff" stroke-width="3.200" fill="none" stroke-linecap="round" stroke-linejoin="round"/>',
    "menu": f'<rect x="4" y="7" width="24" height="4.500" rx="2.250" fill="{AZUL}"/><rect x="4" y="13.800" width="24" height="4.500" rx="2.250" fill="{MORADO}"/><rect x="4" y="20.500" width="24" height="4.500" rx="2.250" fill="{MENTA}"/>',
    "mapa": ('<rect x="3" y="8" width="26" height="19" rx="5" fill="#4ff0b8"/><path d="M3 19.500l8-4 6 4 12-6" stroke="#fff" stroke-opacity=".7" stroke-width="2" fill="none"/>'
             f'<path d="M16 3c-3.900 0-7 3-7 6.800 0 5 7 12 7 12s7-7 7-12C23 6 19.900 3 16 3z" fill="{AZUL}"/><circle cx="16" cy="9.800" r="2.600" fill="#fff"/>'),
    "lupa": f'<circle cx="14" cy="14" r="8.500" fill="#e0e7ff" stroke="{AZUL}" stroke-width="3"/><path d="M20.500 20.500l7 7" stroke="{MARINO}" stroke-width="4" stroke-linecap="round"/>',
}


def _svg(nombre, tam, color=None, extra=""):
    cuerpo = ICONOS[nombre]
    if color:
        cuerpo = cuerpo.replace("currentColor", color)
    return f'<svg {extra} xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" width="{tam}" height="{tam}" aria-hidden="true">{cuerpo}</svg>'


def icono(nombre, tam=18, clase="ic"):
    """Icono en línea para usar dentro de HTML (toma el color del texto donde se coloque)."""
    return _svg(nombre, tam, extra=f'class="{clase}"')


def uri(nombre, color=AZUL):
    """Icono como imagen incrustada, para usarlo de fondo en CSS."""
    return "data:image/svg+xml," + quote(_svg(nombre, 32, color), safe="/:=,;'()")


def simbolos(nombres):
    """Definiciones <symbol> para reutilizar iconos dentro de otro SVG (mapa)."""
    return "".join(f'<symbol id="i-{n}" viewBox="0 0 32 32">{ICONOS[n]}</symbol>' for n in nombres)


# Botones de Streamlit (por su `key`) y el icono que llevan antes del texto
ICONOS_BOTONES = {
    **{f"nav_{k}": i for k, i in (("panel", "panel"), ("vigilantes", "vigilante"), ("reservas", "reserva"), ("mantenimiento", "cono"),
                                  ("historial", "historial"), ("usuarios", "usuarios"), ("bot", "bot"), ("excursiones", "bus"))},
    **{f"nav2_{k}": i for k, i in (("panel", "panel"), ("vigilantes", "vigilante"), ("reservas", "reserva"), ("mantenimiento", "cono"),
                                   ("historial", "historial"), ("usuarios", "usuarios"), ("bot", "bot"), ("excursiones", "bus"))},
    "probar_voz": "sonido", "salir_lateral": "salir", "salir_arriba": "salir", "volver": "volver",
    "res_llegada": "auto", "res_finalizar": "ok", "res_cancelar": "cancelar", "man_poner": "cono", "man_finalizar": "ok", "exc_guardar": "bus", "exc_cancelar": "cancelar",
}


@lru_cache(maxsize=1)
def css_botones():
    """CSS que pone el icono propio al inicio de cada botón (en una fichita blanca, para verse bien en el menú oscuro)."""
    todos = ", ".join(f".st-key-{k} button::before" for k in ICONOS_BOTONES)
    reglas = [todos + " {content:''; flex:none; width:26px; height:26px; margin-right:10px; border-radius:8px;"
              " background-color:#fff; background-position:center; background-repeat:no-repeat; background-size:18px;"
              " box-shadow:0 0 0 1px rgba(20,33,61,.12)}"]
    for clave, nombre in ICONOS_BOTONES.items():
        reglas.append(f".st-key-{clave} button::before {{background-image:url(\"{uri(nombre)}\")}}")
    reglas.append(".st-key-nav_panel button, .st-key-nav_vigilantes button, .st-key-nav_reservas button, .st-key-nav_mantenimiento button,"
                  " .st-key-nav_historial button, .st-key-nav_usuarios button, .st-key-nav_bot button, .st-key-nav_excursiones button {justify-content:flex-start}")
    return "\n".join(reglas)
