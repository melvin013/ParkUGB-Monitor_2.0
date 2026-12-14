"""Prueba de humo de la interfaz con un Streamlit simulado: ejecuta cada página de cada rol sin errores."""
import importlib
import sys
import types
from unittest.mock import MagicMock

import pytest

from datos import db
from datos.config import PERMISOS, USUARIOS_DEMO


TITULOS_MENU = ("Panel", "Vigilantes", "Reservas", "Mantenimiento", "Excursiones", "Historial", "Usuarios", "Gerardo Bot")


class SesionFalsa(dict):
    def setdefault(self, k, v):
        return super().setdefault(k, v)


def crear_st(sesion):
    st = MagicMock(name="streamlit")
    st.session_state = sesion
    class Contenedor:
        """Columna/pestaña simulada: delega los widgets en st y sirve como bloque `with`."""
        def __getattr__(self, nombre):
            return getattr(st, nombre)
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False
    st.columns.side_effect = lambda n, *a, **k: [Contenedor() for _ in range(n if isinstance(n, int) else len(n))]
    st.tabs.side_effect = lambda etiquetas: [Contenedor() for _ in etiquetas]
    st.form.side_effect = lambda *a, **k: Contenedor()
    st.sidebar = Contenedor()
    st.toggle.side_effect = lambda *a, value=True, **k: value
    st.selectbox.side_effect = lambda etiqueta, opciones, *a, **k: list(opciones)[k.get("index", 0)] if list(opciones) else None
    st.multiselect.side_effect = lambda e, o, default=None, **k: default or []
    st.radio.side_effect = lambda etiqueta, opciones, *a, **k: list(opciones)[0]
    st.button.return_value = False
    st.form_submit_button.return_value = False
    st.text_input.return_value = ""
    st.chat_input.return_value = None
    st.fragment.side_effect = lambda **k: (lambda f: f)
    st.cache_resource.side_effect = lambda f: (lambda cache={}: cache.setdefault("v", f()))
    st.number_input.return_value = 2
    return st


@pytest.mark.parametrize("rol_usuario", [u for u in USUARIOS_DEMO] + [None])
def test_cada_rol_renderiza(tmp_path, monkeypatch, rol_usuario):
    monkeypatch.setattr(db, "RUTA", tmp_path / "t.db")
    sesion = SesionFalsa()
    st = crear_st(sesion)
    comp = types.ModuleType("streamlit.components.v1")
    comp.html = MagicMock()
    comp.declare_component = MagicMock(return_value=MagicMock(return_value=None))
    st_pkg = types.ModuleType("streamlit.components")
    monkeypatch.setitem(sys.modules, "streamlit", st)
    monkeypatch.setitem(sys.modules, "streamlit.components", st_pkg)
    monkeypatch.setitem(sys.modules, "streamlit.components.v1", comp)
    st.components = st_pkg
    st_pkg.v1 = comp
    for m in ("app", "interfaz.paginas"):
        sys.modules.pop(m, None)
    if rol_usuario:
        usuario, nombre, rol, aula, _ = rol_usuario
        sesion["cuenta"] = {"usuario": usuario, "nombre": nombre, "rol": rol, "aula": aula}
    importlib.import_module("app")   # ejecuta main() al importar
    # cada bloque <style> va solo en su propia llamada (si se pegan, Markdown muestra el CSS como texto en pantalla)
    estilos = [c.args[0] for c in st.markdown.call_args_list if c.args and "<style>" in str(c.args[0]) and "login-ugb" not in str(c.args[0])]
    assert estilos and all(e.lstrip().startswith("<style>") and e.count("<style>") == 1 and e.rstrip().endswith("</style>") for e in estilos)
    if rol_usuario:
        etiquetas = [c.args[0] for c in st.button.call_args_list]
        # cada opción aparece en el menú lateral y en el menú de respaldo de la barra superior
        assert sum(1 for e in etiquetas if e in TITULOS_MENU) == 2 * len(PERMISOS[rol])
        assert "Cerrar sesión" in etiquetas
    else:
        assert st.form_submit_button.call_count == 5   # un formulario por tipo de acceso
    st.error.assert_not_called()
    for m in ("app", "interfaz.paginas"):
        sys.modules.pop(m, None)


def _entorno(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "RUTA", tmp_path / "t.db")
    db.crear_tablas()
    sesion = SesionFalsa()
    st = crear_st(sesion)
    comp = types.ModuleType("streamlit.components.v1")
    comp.html = MagicMock()
    comp.declare_component = MagicMock(return_value=MagicMock(return_value=None))
    pkg = types.ModuleType("streamlit.components")
    pkg.v1 = comp
    st.components = pkg
    monkeypatch.setitem(sys.modules, "streamlit", st)
    monkeypatch.setitem(sys.modules, "streamlit.components", pkg)
    monkeypatch.setitem(sys.modules, "streamlit.components.v1", comp)
    sys.modules.pop("interfaz.paginas", None)
    return st, importlib.import_module("interfaz.paginas")


def test_reserva_simple_nombre_dia_y_parqueo_asignado(tmp_path, monkeypatch):
    from datetime import date
    from logica.estado import crear_estado
    st, paginas = _entorno(tmp_path, monkeypatch)
    estado = crear_estado()
    for e in estado.espacios:
        e["ocupado"] = False
    vig = {"usuario": "vigilante", "nombre": "Vigilante Demo", "rol": "vigilante", "aula": None}
    st.text_input.side_effect = lambda etiqueta, *a, **k: "Visita del Ministerio de Educación" if etiqueta == "Nombre de la reserva" else ""
    st.date_input.return_value = date.today()
    st.selectbox.side_effect = lambda etiqueta, opciones, *a, **k: "C" if etiqueta == "Zona" else list(opciones)[0]
    st.number_input.return_value = 3
    st.button.side_effect = lambda texto, *a, **k: texto == "Reservar"
    paginas.pagina_reservas(estado, vig)
    st.error.assert_not_called()
    r = db.obtener_reservas()
    nums = sorted(int(x["espacio"][1:]) for x in r)
    assert nums == list(range(nums[0], nums[0] + 3))                                                                   # tres espacios juntos en C
    assert all(x["visitante"] == "Visita del Ministerio de Educación" and x["estado"] == "Reservada" and x["zona"] == "C" for x in r)
    marcados = [e["id"] for e in estado.espacios if e.get("reserva")]
    assert sorted(marcados) == sorted(x["espacio"] for x in r)                                                         # hoy: ya se ve en el mapa
    # cancelar una
    st.button.side_effect = lambda texto, *a, **k: texto == "Cancelar reserva"
    paginas.pagina_reservas(estado, vig)
    assert [x["estado"] for x in db.obtener_reservas()].count("Cancelada") == 1 and len([e for e in estado.espacios if e.get("reserva")]) == 2


def test_reserva_sin_nombre_no_guarda(tmp_path, monkeypatch):
    from logica.estado import crear_estado
    st, paginas = _entorno(tmp_path, monkeypatch)
    estado = crear_estado()
    vig = {"usuario": "v", "nombre": "V", "rol": "vigilante", "aula": None}
    st.button.side_effect = lambda texto, *a, **k: texto == "Reservar"
    paginas.pagina_reservas(estado, vig)
    assert st.error.called and db.obtener_reservas() == []


def test_estudiante_no_ve_formulario(tmp_path, monkeypatch):
    from logica.estado import crear_estado
    st, paginas = _entorno(tmp_path, monkeypatch)
    paginas.pagina_reservas(crear_estado(), {"usuario": "e", "nombre": "E", "rol": "estudiante", "aula": None})
    st.text_input.assert_not_called()
    assert not any(c.args and c.args[0] == "Reservar" for c in st.button.call_args_list)


def test_mantenimiento_desde_la_interfaz(tmp_path, monkeypatch):
    from logica.estado import crear_estado
    st, paginas = _entorno(tmp_path, monkeypatch)
    estado = crear_estado()
    admin = {"usuario": "admin", "nombre": "Admin", "rol": "administrador", "aula": None}
    st.selectbox.side_effect = lambda etiqueta, opciones, *a, **k: "C" if etiqueta == "Zona" else list(opciones)[0]
    st.number_input.side_effect = lambda etiqueta, *a, **k: 1 if "Desde" in etiqueta else 4
    st.button.side_effect = lambda texto, *a, **k: "Poner en mantenimiento" in texto
    paginas.pagina_mantenimiento(estado, admin)
    assert [e["id"] for e in estado.espacios if e["mantenimiento"]] == ["C001", "C002", "C003", "C004"]
    assert len(db.obtener_mantenimientos_activos()) == 1
    st.button.side_effect = lambda texto, *a, **k: "Finalizar" in texto
    paginas.pagina_mantenimiento(estado, admin)
    assert not any(e["mantenimiento"] for e in estado.espacios) and db.obtener_mantenimientos_activos() == []


def test_vigilante_no_puede_poner_mantenimiento(tmp_path, monkeypatch):
    from logica.estado import crear_estado
    st, paginas = _entorno(tmp_path, monkeypatch)
    paginas.pagina_mantenimiento(crear_estado(), {"usuario": "v", "nombre": "V", "rol": "vigilante", "aula": None})
    assert not any(c for c in st.button.call_args_list)



def _importar_app(monkeypatch, tmp_path, sesion):
    monkeypatch.setattr(db, "RUTA", tmp_path / "t.db")
    st = crear_st(sesion)
    comp = types.ModuleType("streamlit.components.v1")
    comp.html = MagicMock()
    comp.declare_component = MagicMock(return_value=MagicMock(return_value=None))
    pkg = types.ModuleType("streamlit.components")
    pkg.v1 = comp
    st.components = pkg
    monkeypatch.setitem(sys.modules, "streamlit", st)
    monkeypatch.setitem(sys.modules, "streamlit.components", pkg)
    monkeypatch.setitem(sys.modules, "streamlit.components.v1", comp)
    for m in ("app", "interfaz.paginas"):
        sys.modules.pop(m, None)
    importlib.import_module("app")
    sys.modules.pop("app", None)
    return st


@pytest.mark.parametrize("rol", list(PERMISOS))
def test_todas_las_paginas_de_cada_rol_y_boton_volver(tmp_path, monkeypatch, rol):
    cuenta = {"usuario": rol, "nombre": rol.title(), "rol": rol, "aula": None}
    for pagina in PERMISOS[rol]:
        sesion = SesionFalsa(cuenta=cuenta, pagina=pagina)
        st = _importar_app(monkeypatch, tmp_path, sesion)
        st.error.assert_not_called()
        etiquetas = [c.args[0] for c in st.button.call_args_list]
        assert ("Volver al panel" in etiquetas) == (pagina != "panel")     # siempre hay cómo regresar


def test_boton_volver_regresa_al_panel(tmp_path, monkeypatch):
    sesion = SesionFalsa(cuenta={"usuario": "a", "nombre": "A", "rol": "administrador", "aula": None}, pagina="mantenimiento")
    crear = crear_st
    monkeypatch.setattr(sys.modules[__name__], "crear_st", lambda s: _con_boton(crear(s), "Volver"))
    _importar_app(monkeypatch, tmp_path, sesion)
    assert sesion["pagina"] == "panel"


def _con_boton(st, texto):
    st.button.side_effect = lambda etiqueta, *a, **k: texto in etiqueta
    return st


def test_cerrar_sesion_limpia_la_sesion(tmp_path, monkeypatch):
    sesion = SesionFalsa(cuenta={"usuario": "a", "nombre": "A", "rol": "monitor", "aula": None}, pagina="historial", res_sel="A010")
    crear = crear_st
    monkeypatch.setattr(sys.modules[__name__], "crear_st", lambda s: _con_boton(crear(s), "Cerrar sesión"))
    _importar_app(monkeypatch, tmp_path, sesion)
    assert "cuenta" not in sesion and "pagina" not in sesion and "res_sel" not in sesion


def test_navegar_desde_el_menu(tmp_path, monkeypatch):
    sesion = SesionFalsa(cuenta={"usuario": "a", "nombre": "A", "rol": "administrador", "aula": None}, pagina="panel")
    crear = crear_st
    monkeypatch.setattr(sys.modules[__name__], "crear_st", lambda s: _con_boton(crear(s), "Mantenimiento"))
    _importar_app(monkeypatch, tmp_path, sesion)
    assert sesion["pagina"] == "mantenimiento"


def test_el_css_no_oculta_el_boton_del_menu_lateral():
    from interfaz.estilos import CSS
    assert 'stToolbar"], [data-testid="stAppDeployButton"]' not in CSS and "min-width:290px" not in CSS
    assert "stExpandSidebarButton" in CSS and "collapsedControl" in CSS
