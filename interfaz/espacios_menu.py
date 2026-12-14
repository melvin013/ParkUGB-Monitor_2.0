"""Componente de Streamlit con los cuadros de los espacios: seleccionar, clic derecho y menú según el rol.

Es una página HTML propia (interfaz/componente_espacios/index.html) que habla con Streamlit con su protocolo estándar:
recibe el HTML de las zonas y las opciones permitidas, y devuelve {accion, ids, nombre, fecha, nonce} cuando se elige una opción.
"""
from pathlib import Path

import streamlit.components.v1 as components

from interfaz.estilos import CSS

RUTA = Path(__file__).parent / "componente_espacios"
_componente = None


def _css_sin_etiquetas():
    return CSS.replace("<style>", "").replace("</style>", "")


def mostrar(html, acciones, key="espacios_menu"):
    """Dibuja las zonas y devuelve la última opción elegida (o None). Compare el `nonce` para no repetir una acción ya aplicada."""
    global _componente
    if _componente is None:
        _componente = components.declare_component("espacios_menu", path=str(RUTA))
    return _componente(html=html, css=_css_sin_etiquetas(), acciones=acciones, key=key, default=None)
