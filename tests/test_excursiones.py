"""Excursiones: programación, límite de buses en la calle, mapa, panel, permisos y Gerardo Bot."""
from datetime import date, datetime, time, timedelta

from datos import db
from datos.config import LUGARES_BUSES, PERMISOS
from fuente_datos.simulador import crear_espacios
from logica import excursiones as exc
from logica.asistente import analizar
from tests.test_interfaz_simulada import _entorno

HOY = datetime.now().strftime("%Y-%m-%d")
MANANA = (date.today() + timedelta(days=1)).strftime("%Y-%m-%d")


def ex(id=1, fecha=HOY, salida="07:00", regreso="15:00", buses=2, estado="Programada", destino="Tazumal", estudiantes=60):
    return {"id": id, "fecha": fecha, "hora_salida": salida, "hora_regreso": regreso, "buses": buses, "estado": estado,
            "destino": destino, "estudiantes": estudiantes, "docente": "Docente Demo", "usuario": "docente", "asignatura": "", "notas": ""}


def datos(**cambios):
    d = {"destino": "Tazumal", "fecha": MANANA, "hora_salida": "07:00", "hora_regreso": "15:00", "buses": 2, "estudiantes": 60}
    d.update(cambios)
    return d


def test_validaciones_de_la_excursion():
    assert exc.validar(datos(), [], HOY) == []
    assert any("destino" in e for e in exc.validar(datos(destino="ab"), [], HOY))
    assert any("anterior a hoy" in e for e in exc.validar(datos(fecha="2020-01-01"), [], HOY))
    assert any("posterior" in e for e in exc.validar(datos(hora_salida="15:00", hora_regreso="07:00"), [], HOY))
    assert any("lugar para 1 a 3" in e for e in exc.validar(datos(buses=4), [], HOY))
    assert any("no caben" in e for e in exc.validar(datos(buses=1, estudiantes=120), [], HOY))


def test_la_calle_no_admite_mas_buses_de_los_que_caben():
    reservada = [ex(fecha=MANANA, buses=2)]
    errores = exc.validar(datos(buses=2, hora_salida="09:00", hora_regreso="12:00"), reservada, HOY)
    assert any("solo tiene 3 lugares" in e and "quedan 1" in e for e in errores)
    assert exc.validar(datos(buses=1, hora_salida="09:00", hora_regreso="12:00", estudiantes=30), reservada, HOY) == []
    assert exc.validar(datos(buses=2, hora_salida="18:00", hora_regreso="20:00"), reservada, HOY) == []       # otro horario
    assert exc.validar(datos(buses=2, fecha=(date.today() + timedelta(days=2)).strftime("%Y-%m-%d")), reservada, HOY) == []   # otro día
    cancelada = [ex(fecha=MANANA, buses=3, estado="Cancelada")]
    assert exc.validar(datos(buses=3, estudiantes=100), cancelada, HOY) == []                                    # las canceladas no ocupan


def test_buses_en_calle_segun_la_hora():
    lista = [ex(salida="07:00", regreso="15:00", buses=2)]
    antes = exc.buses_en_calle(lista, datetime.combine(date.today(), time(5, 0)))
    assert [b["estado"] for b in antes if b] == ["reservado", "reservado"] and antes[2] is None
    en_calle = exc.buses_en_calle(lista, datetime.combine(date.today(), time(6, 40)))       # 20 min antes de la salida
    assert [b["estado"] for b in en_calle if b] == ["presente", "presente"]
    assert exc.buses_en_calle(lista, datetime.combine(date.today(), time(16, 0))) == [None] * LUGARES_BUSES      # ya regresaron
    assert len(exc.buses_en_calle([ex(buses=3), ex(id=2, buses=3)], datetime.now())) == LUGARES_BUSES


def test_guardar_y_consultar_en_la_base_de_datos(bd):
    d = {**datos(), "docente": "Docente Demo", "usuario": "docente", "asignatura": "Historia", "notas": "Salen juntos"}
    eid = bd.crear_excursion(d)
    assert eid and bd.obtener_excursiones(HOY)[0]["destino"] == "Tazumal" and bd.obtener_excursiones(HOY)[0]["estado"] == "Programada"
    assert bd.obtener_excursiones("2999-01-01") == []
    bd.actualizar_estado_excursion(eid, "Cancelada")
    assert exc.proximas(bd.obtener_excursiones(HOY), HOY) == []


def test_mapa_muestra_la_bahia_y_los_buses():
    from interfaz.mapa_svg import html_mapa
    esp = crear_espacios()
    libre = html_mapa(esp, None, [], datetime.combine(date.today(), time(10, 0)))
    con_bus = html_mapa(esp, None, [ex(buses=2)], datetime.combine(date.today(), time(10, 0)))
    assert "G · Buses" in libre and "Abordaje" in libre and "libre" in libre and "bus en la calle" not in libre
    assert "2 buses en calle" in con_bus and con_bus.count("bus en la calle") >= 2
    zoom = html_mapa(esp, "G", [ex(buses=1)], datetime.combine(date.today(), time(10, 0)))
    assert "Calle de abordaje y buses" in zoom and 'viewBox="940 90 560 361"' in zoom and "1 de 3 lugares" in zoom


def test_pagina_de_excursiones_docente_registra_y_vigilante_solo_consulta(tmp_path, monkeypatch):
    from logica.estado import crear_estado
    st, paginas = _entorno(tmp_path, monkeypatch)
    estado = crear_estado()
    docente = {"usuario": "docente", "nombre": "Docente Demo", "rol": "docente", "aula": None}
    st.text_input.side_effect = lambda etiqueta, *a, **k: "Parque Tazumal" if etiqueta == "Destino" else ""
    st.date_input.return_value = date.today() + timedelta(days=1)
    st.time_input.side_effect = lambda etiqueta, *a, **k: time(7, 0) if "salida" in etiqueta else time(15, 0)
    st.selectbox.side_effect = lambda etiqueta, opciones, *a, **k: 2 if etiqueta == "Cantidad de buses" else list(opciones)[0]
    st.number_input.return_value = 60
    st.text_area.return_value = "Salen juntos"
    st.button.side_effect = lambda texto, *a, **k: texto == "Guardar excursión"
    paginas.pagina_excursiones(estado, docente)
    guardadas = db.obtener_excursiones(HOY)
    assert len(guardadas) == 1 and guardadas[0]["buses"] == 2 and guardadas[0]["docente"] == "Docente Demo" and guardadas[0]["usuario"] == "docente"
    assert any(e["tipo"] == "EXCURSIÓN" for e in db.obtener_eventos(5))
    # otra del mismo horario con 2 buses: no cabe y se avisa
    st.error.reset_mock()
    paginas.pagina_excursiones(estado, docente)
    assert st.error.called and len(db.obtener_excursiones(HOY)) == 1
    # el vigilante ve la lista pero no tiene formulario ni botón de guardar
    st.button.reset_mock()
    st.text_input.reset_mock()
    paginas.pagina_excursiones(estado, {"usuario": "v", "nombre": "V", "rol": "vigilante", "aula": None})
    assert not st.text_input.called and not st.button.called
    # el docente cancela la suya
    st.button.side_effect = lambda texto, *a, **k: texto == "Cancelar excursión"
    paginas.pagina_excursiones(estado, docente)
    assert db.obtener_excursiones(HOY)[0]["estado"] == "Cancelada"


def test_permisos_y_banner_del_panel():
    from interfaz.componentes import html_excursiones_hoy
    assert "excursiones" in PERMISOS["docente"] and "excursiones" in PERMISOS["vigilante"] and "excursiones" in PERMISOS["administrador"]
    assert "excursiones" not in PERMISOS["estudiante"]
    ahora = datetime.now()
    assert "Hoy no hay excursiones" in html_excursiones_hoy([], ahora) and "máximo 2 minutos" in html_excursiones_hoy([], ahora)
    html = html_excursiones_hoy([ex(destino="Tazumal")], ahora)
    assert "Excursiones de hoy" in html and "Tazumal" in html and "30 min antes" in html
    assert "La próxima" in html_excursiones_hoy([ex(fecha=MANANA, destino="Joya de Cerén")], ahora)


def test_gerardo_bot_sobre_excursiones_y_abordaje():
    esp, ahora = crear_espacios(), datetime.now()
    r = analizar("¿hay excursiones hoy?", esp, excursiones=[ex(destino="Tazumal")], ahora=ahora)
    assert r["intencion"] == "excursion" and "Tazumal" in r["texto"] and "06:30" in r["texto"]
    assert "próxima" in analizar("hay buses?", esp, excursiones=[ex(fecha=MANANA)], ahora=ahora)["texto"]
    assert "pestaña Excursiones" in analizar("hay excursiones", esp, excursiones=[], ahora=ahora)["texto"]
    r = analizar("¿dónde dejan los estudiantes los taxis y uber?", esp)
    assert r["intencion"] == "abordaje" and "2 minutos" in r["texto"] and "zona D" in r["texto"]
    assert analizar("busco un parqueo", esp)["intencion"] == "recomendar"            # «busco» no es «bus»
