"""Clic derecho sobre los espacios: permisos por rol, acciones, reservas por día y el componente."""
import json
from datetime import date, timedelta
from pathlib import Path

import pytest

from datos import db
from fuente_datos.simulador import crear_espacios
from logica import acciones as acc
from logica import reservas
from logica.estado import crear_estado, sincronizar_reservas
from tests.test_interfaz_simulada import _entorno

HOY = date.today().strftime("%Y-%m-%d")
MANANA = (date.today() + timedelta(days=1)).strftime("%Y-%m-%d")


def libres():
    esp = crear_espacios()
    for e in esp:
        e.update(ocupado=False, reserva=None, mantenimiento=None)
    return esp


def ids(rol):
    return [a["id"] for a in acc.acciones_permitidas(rol)]


def test_cada_rol_ve_solo_sus_opciones():
    assert ids("estudiante") == [] and ids("docente") == []
    assert ids("vigilante") == ["libre", "reserva"]
    assert ids("monitor") == ["libre", "mantenimiento"]
    assert ids("administrador") == ["libre", "mantenimiento", "reserva"]


def test_el_servidor_rechaza_lo_que_el_rol_no_puede(bd):
    esp = libres()
    for rol, accion in (("estudiante", "libre"), ("docente", "reserva"), ("vigilante", "mantenimiento"), ("monitor", "reserva")):
        hechos, avisos = acc.aplicar(esp, accion, ["A009"], rol, "x", bd, extra={"nombre": "Visita", "fecha": HOY})
        assert hechos == [] and avisos and "no puede" in avisos[0]
    assert not any(e["mantenimiento"] or e["reserva"] for e in esp)


def test_mantenimiento_por_monitoreo_agrupa_en_tramos_y_se_puede_liberar_uno(bd):
    esp = libres()
    hechos, avisos = acc.aplicar(esp, "mantenimiento", ["A009", "A010", "A011", "A020"], "monitor", "Monitor", bd)
    assert avisos == [] and len(hechos) == 2                                         # dos tramos: 9-11 y 20
    assert [e["id"] for e in esp if e["mantenimiento"]] == ["A009", "A010", "A011", "A020"]
    assert [(m["desde"], m["hasta"]) for m in bd.obtener_mantenimientos_activos()] == [(9, 11), (20, 20)]
    hechos, avisos = acc.aplicar(esp, "libre", ["A010"], "monitor", "Monitor", bd)       # libera uno del medio: el tramo se parte
    assert [e["id"] for e in esp if e["mantenimiento"]] == ["A009", "A011", "A020"]
    assert [(m["desde"], m["hasta"]) for m in bd.obtener_mantenimientos_activos()] == [(9, 9), (11, 11), (20, 20)]


def test_vigilante_no_puede_quitar_mantenimiento_ni_monitor_liberar_reservas(bd):
    esp = libres()
    acc.aplicar(esp, "mantenimiento", ["B005"], "administrador", "Admin", bd)
    hechos, avisos = acc.aplicar(esp, "libre", ["B005"], "vigilante", "Vig", bd)
    assert hechos == [] and "solo monitoreo" in avisos[0]
    assert next(e for e in esp if e["id"] == "B005")["mantenimiento"]
    acc.aplicar(esp, "reserva", ["C030"], "vigilante", "Vig", bd, {"nombre": "Visita", "fecha": HOY})
    hechos, avisos = acc.aplicar(esp, "libre", ["C030"], "monitor", "Mon", bd)
    assert hechos == [] and "vigilante" in avisos[0] and next(e for e in esp if e["id"] == "C030")["reserva"]


def test_reserva_con_nombre_y_dia(bd):
    esp = libres()
    hechos, avisos = acc.aplicar(esp, "reserva", ["C030", "C031"], "vigilante", "Vigilante Demo", bd,
                                 {"nombre": "Visita del Ministerio de Educación", "fecha": HOY})
    assert avisos == [] and len(hechos) == 2 and all(e["reserva"] for e in esp if e["id"] in ("C030", "C031"))
    guardadas = bd.obtener_reservas()
    assert {r["espacio"] for r in guardadas} == {"C030", "C031"} and all(r["visitante"] == "Visita del Ministerio de Educación" and r["fecha"] == HOY for r in guardadas)
    # para otro día queda guardada pero no bloquea hoy
    hechos, avisos = acc.aplicar(esp, "reserva", ["C040"], "vigilante", "Vig", bd, {"nombre": "Reunión de decanos", "fecha": MANANA})
    assert hechos and not next(e for e in esp if e["id"] == "C040")["reserva"]
    # validaciones: sin nombre, día pasado, espacio accesible, espacio ocupado
    assert acc.aplicar(esp, "reserva", ["C050"], "vigilante", "Vig", bd, {"nombre": "", "fecha": HOY})[0] == []
    assert acc.aplicar(esp, "reserva", ["C050"], "vigilante", "Vig", bd, {"nombre": "Visita", "fecha": "2020-01-01"})[0] == []
    accesible = next(e["id"] for e in esp if e["tipo"] == "discapacidad")
    assert "no se reservan" in acc.aplicar(esp, "reserva", [accesible], "vigilante", "Vig", bd, {"nombre": "Visita", "fecha": HOY})[1][0]
    next(e for e in esp if e["id"] == "C060")["ocupado"] = True
    assert "no está libre" in acc.aplicar(esp, "reserva", ["C060"], "vigilante", "Vig", bd, {"nombre": "Visita", "fecha": HOY})[1][0]


def test_libre_libera_reservas_y_ocupados_para_el_vigilante(bd):
    esp = libres()
    acc.aplicar(esp, "reserva", ["C030"], "vigilante", "Vig", bd, {"nombre": "Visita", "fecha": HOY})
    next(e for e in esp if e["id"] == "C031")["ocupado"] = True
    hechos, avisos = acc.aplicar(esp, "libre", ["C030", "C031", "C032"], "vigilante", "Vig", bd)
    assert len(hechos) == 2 and len(avisos) == 1 and "ya estaba libre" in avisos[0]
    assert not any(e["reserva"] or e["ocupado"] for e in esp if e["id"] in ("C030", "C031"))
    assert bd.obtener_reservas()[0]["estado"] == "Cancelada"


def test_reservas_por_dia_se_activan_y_vencen(bd):
    estado = crear_estado()
    for e in estado.espacios:
        e["ocupado"] = False
    r_hoy = bd.crear_reserva_simple("Hoy", HOY, "C", "C030", "v")
    r_manana = bd.crear_reserva_simple("Mañana", MANANA, "C", "C031", "v")
    r_ayer = bd.crear_reserva_simple("Ayer", (date.today() - timedelta(days=1)).strftime("%Y-%m-%d"), "C", "C032", "v")
    vencidas = sincronizar_reservas(estado, bd.obtener_reservas_activas())
    por_id = {e["id"]: e for e in estado.espacios}
    assert por_id["C030"]["reserva"] == r_hoy and not por_id["C031"]["reserva"] and not por_id["C032"]["reserva"]
    assert vencidas == [r_ayer]
    estado2 = crear_estado(bd.obtener_reservas_activas())                         # al arrancar también se respeta el día
    assert {e["id"] for e in estado2.espacios if e["reserva"]} == {"C030"}
    assert r_manana


def test_asignar_busca_espacios_juntos():
    esp = libres()
    assert len(reservas.asignar(esp, "C", 3)) == 3
    ids_c = reservas.asignar(esp, "C", 4)
    nums = [int(i[1:]) for i in ids_c]
    assert nums == list(range(nums[0], nums[0] + 4))
    assert reservas.asignar(esp, "C", 500) == reservas.candidatos(esp, "C")
    assert reservas.dia_texto("2026-12-01") == "martes 1 de diciembre"


def test_migracion_agrega_la_columna_fecha_a_bases_viejas(tmp_path, monkeypatch):
    import sqlite3
    ruta = tmp_path / "vieja.db"
    with sqlite3.connect(ruta) as c:
        c.execute("CREATE TABLE reservas (id INTEGER PRIMARY KEY AUTOINCREMENT, creada TEXT NOT NULL, visitante TEXT NOT NULL, documento TEXT NOT NULL,"
                  " telefono TEXT, vehiculo TEXT NOT NULL, placa TEXT NOT NULL, visita_a TEXT NOT NULL, motivo TEXT NOT NULL, zona TEXT NOT NULL,"
                  " espacio TEXT NOT NULL, horas INTEGER NOT NULL, estado TEXT NOT NULL, vigilante TEXT NOT NULL)")
    monkeypatch.setattr(db, "RUTA", ruta)
    assert db.crear_tablas() and db.crear_reserva_simple("Visita", HOY, "A", "A010", "v")
    assert db.obtener_reservas()[0]["fecha"] == HOY


def test_slot_y_componente_tienen_lo_necesario():
    from interfaz.componentes import html_slot, html_zonas_interactivas
    esp = crear_espacios()
    assert 'data-id="A001"' in html_slot(esp[0])
    html = html_zonas_interactivas(esp)
    assert html.count("data-id=") == len(esp) and "zona ancho" in html
    pagina = (Path(__file__).parent.parent / "interfaz" / "componente_espacios" / "index.html").read_text(encoding="utf-8")
    for pieza in ("streamlit:componentReady", "streamlit:setComponentValue", "streamlit:render", "contextmenu", "Nueva reserva", "nonce"):
        assert pieza in pagina


def test_panel_aplica_la_accion_una_sola_vez(tmp_path, monkeypatch):
    st, paginas = _entorno(tmp_path, monkeypatch)
    estado = crear_estado()
    for e in estado.espacios:
        e.update(ocupado=False, reserva=None, mantenimiento=None)
    monitor = {"usuario": "monitor", "nombre": "Monitor", "rol": "monitor", "aula": None}
    valor = {"accion": "mantenimiento", "ids": ["A009", "A010"], "nonce": "1-1"}
    assert paginas._procesar_menu(valor, estado, monitor) is True
    assert [e["id"] for e in estado.espacios if e["mantenimiento"]] == ["A009", "A010"]
    assert paginas._procesar_menu(valor, estado, monitor) is False                 # el mismo mensaje no se repite
    assert len(db.obtener_mantenimientos_activos()) == 1
    assert paginas._procesar_menu(None, estado, monitor) is False
    # un estudiante que enviara el mensaje a mano no logra nada
    est = {"usuario": "e", "nombre": "E", "rol": "estudiante", "aula": None}
    assert paginas._procesar_menu({"accion": "libre", "ids": ["A009"], "nonce": "2-1"}, estado, est) is True
    assert next(e for e in estado.espacios if e["id"] == "A009")["mantenimiento"]
    hechos, avisos, _ = st.session_state["menu_msg"]
    assert hechos == [] and "no puede" in avisos[0]
