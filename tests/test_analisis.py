"""Pruebas del análisis de tendencias y de la inteligencia (basada en reglas) de Gerardo Bot."""
from fuente_datos.simulador import crear_espacios
from logica import analisis
from logica.asistente import SUGERENCIAS, analizar, responder


def serie(zona, inicio, paso, n=12, cada=5):
    """n muestras cada `cada` segundos en las que los libres de `zona` cambian `paso` por muestra."""
    return [(1000 + i * cada, {z: (inicio + paso * i if z == zona else 50) for z in "ABCE"}) for i in range(n)]


def test_pendiente_exacta_y_tiempo_para_llenarse():
    # 12 libres por minuto menos: 1 por muestra cada 5 s
    m = serie("B", 40, -1)
    p = analisis.pronostico(m, "B", libres_ahora=29)
    assert p["tendencia"] == "llenándose" and p["ritmo"] == -12.0 and p["ajuste"] == 100
    assert p["minutos_lleno"] == round(29 / 12)
    assert analisis.pronostico(serie("B", 10, 1), "B", 21)["tendencia"] == "liberándose"
    assert analisis.pronostico(serie("B", 10, 0), "B", 10)["tendencia"] == "estable"


def test_sin_datos_suficientes_no_inventa_nada():
    assert analisis.pronostico([], "A", 5)["tendencia"] == "sin datos"
    assert analisis.pronostico(serie("A", 40, -1, n=3), "A", 38)["tendencia"] == "sin datos"
    assert analisis.pronostico(serie("A", 40, -1, n=12, cada=1), "A", 29)["tendencia"] == "sin datos"      # abarca menos de 20 s


def test_la_recomendacion_prefiere_mas_libres_y_evita_la_que_se_llena():
    esp = crear_espacios()
    for e in esp:                                    # A casi vacía, el resto lleno
        if e["tipo"] == "normal":
            e["ocupado"] = e["zona"] != "A"
    rec = analisis.recomendar(esp, [])
    assert rec["zona"] == "A" and 0 < rec["indice"] <= 100
    for e in esp:
        if e["tipo"] == "normal":
            e["ocupado"] = True
    assert analisis.recomendar(esp, []) is None


def test_la_muestra_se_guarda_en_el_estado_y_se_limpia_al_reiniciar():
    from logica.estado import crear_estado
    est = crear_estado()
    assert len(est.muestras) == 1
    for i in range(5):
        est.avanzar(ahora=100.0 + i * 3)
    assert len(est.muestras) == 6 and set(est.muestras[-1][1]) == {"A", "B", "C", "E"}
    est.reiniciar()
    assert len(est.muestras) == 0


def test_bot_entiende_errores_de_ortografia_y_nombres_de_zonas():
    esp = crear_espacios()
    assert analizar("cuantos libress hay", esp)["intencion"] == "libres"
    assert analizar("hay espacio en el audtorio", esp)["zona"] == "A"
    assert analizar("como esta la zona de enfermeria", esp)["zona"] == "E"
    assert analizar("voy a estacionar", esp)["intencion"] == "recomendar"          # la palabra «a» no es la zona A
    assert analizar("compara A y C", esp)["intencion"] == "comparar"
    assert "Zona A" in analizar("compara A y C", esp)["texto"]


def test_bot_recuerda_la_zona_de_la_conversacion():
    esp = crear_espacios()
    h = [("user", "¿cómo está la zona B?"), ("bot", analizar("zona B", esp)["texto"])]
    r = analizar("¿y ahí cuántos hay?", esp, h)
    assert r["zona"] == "B" and r["intencion"] == "zona"
    h = [("user", "¿se va a llenar la zona C?"), ("bot", "…")]
    assert analizar("y la B?", esp, h)["intencion"] == "prediccion"


def test_bot_pronostica_con_datos_y_avisa_cuando_aun_no_los_tiene():
    esp = crear_espacios()
    r = analizar("¿cuánto falta para que se llene la zona B?", esp, [], serie("B", 40, -1))
    assert r["intencion"] == "prediccion" and r["zona"] == "B"
    sin = analizar("¿cuánto falta para que se llene la zona B?", esp, [], [])
    assert "recopilando" in sin["texto"].lower()
    assert analizar("hora pico", esp, [], [], (10, 82.0))["intencion"] == "pico"
    assert "10:00" in analizar("hora pico", esp, [], [], (10, 82.0))["texto"]


def test_resumen_pregunta_desconocida_y_sugerencias():
    esp = crear_espacios()
    assert analizar("dame un resumen", esp)["intencion"] == "resumen"
    r = analizar("cuantos espacios hay libre para motos y autos hoy en la unversidad??", esp)
    assert r["intencion"] in ("moto", "libres")
    assert analizar("xyz qwerty", esp)["intencion"] == "desconocida"
    assert analizar("¿dónde estacionoo?", esp)["intencion"] == "recomendar"
    for pregunta in SUGERENCIAS:                                 # cada botón de sugerencia produce una respuesta real
        r = analizar(pregunta, esp, [], serie("B", 40, -1))
        assert r["intencion"] != "desconocida" and r["texto"], pregunta
    assert responder("", esp).startswith("¡Cuéntame")


def test_tarjeta_de_tendencias_se_dibuja():
    from interfaz.componentes import html_analisis
    esp = crear_espacios()
    html = html_analisis(esp, serie("B", 40, -1), (9, 75.0))
    assert "Análisis de tendencias" in html and "Zona recomendada" in html and "llena en" in html
    assert "Recopilando" in html_analisis(esp, [])


def test_contacto_ugb_en_el_menu_lateral():
    from interfaz.componentes import html_contacto
    html = html_contacto()
    assert 'href="https://www.facebook.com/ugboficial"' in html and "2645 6500" in html
    assert 'href="tel:+50326456500"' in html and 'href="https://ugb.edu.sv/quienes-somos/"' in html
    assert 'google.com/maps/search/?api=1&amp;query=Universidad+Gerardo+Barrios' in html
    assert html.count('target="_blank"') == 3 and "<svg" in html          # los enlaces web abren en otra pestaña; el teléfono marca


def test_resumen_lateral_semaforo_y_zona_recomendada():
    from interfaz.componentes import html_resumen_lateral
    esp = crear_espacios()
    for e in esp:
        if e["tipo"] == "normal":
            e["ocupado"] = e["zona"] != "A"
    html = html_resumen_lateral(esp, [])
    assert "autos libres" in html and "motos libres" in html and "zona A" in html and 'class="side-sem' in html
    assert "Hay espacio" in html or "Casi lleno" in html
    for e in esp:
        e["ocupado"] = True if e["tipo"] == "normal" else e["ocupado"]
    html = html_resumen_lateral(esp, [])
    assert "Lleno" in html and "zona de espera" in html and "rojo" in html


def test_acerca_y_ayuda_por_rol():
    from datos.config import PERMISOS, PROYECTO
    from interfaz.componentes import html_acerca, html_ayuda
    acerca = html_acerca()
    assert all(n in acerca for n in PROYECTO["equipo"]) and "A2SSPO1" in acerca and "Willian Alexis Montes Girón" in acerca
    est, adm = html_ayuda("estudiante"), html_ayuda("administrador")
    assert "Gerardo Bot" in est and "Usuarios" not in est and "Usuarios" in adm
    for rol, paginas in PERMISOS.items():                  # cada pestaña de cada rol tiene su explicación
        assert html_ayuda(rol).count("<li>") == len(paginas)


def test_aviso_de_gerardo_bot_en_la_pagina():
    import importlib
    import sys
    import threading
    import types
    from unittest.mock import MagicMock
    st = MagicMock()
    comp = types.ModuleType("streamlit.components.v1")
    comp.html = MagicMock()
    comp.declare_component = MagicMock(return_value=MagicMock(return_value=None))
    paq = types.ModuleType("streamlit.components")
    paq.v1 = comp
    st.components = paq
    previo = {n: sys.modules.get(n) for n in ("streamlit", "streamlit.components", "streamlit.components.v1", "interfaz.paginas")}
    try:
        for nombre, modulo in (("streamlit", st), ("streamlit.components", paq), ("streamlit.components.v1", comp)):
            sys.modules[nombre] = modulo
        sys.modules.pop("interfaz.paginas", None)
        paginas = importlib.import_module("interfaz.paginas")
        st.session_state = {}
        st.chat_input.return_value = None
        paginas.mostrar_bot = lambda *a, **k: None
        paginas.mostrar_voz = lambda *a, **k: None
        estado = types.SimpleNamespace(lock=threading.RLock(), espacios=crear_espacios(), muestras=[])
        paginas.pagina_bot(estado, {"rol": "estudiante", "nombre": "x"}, False)
        textos = " ".join(str(c.args[0]) for c in st.markdown.call_args_list)
        assert "sistema en prueba y puede cometer errores" in textos
    finally:
        for n, m in previo.items():
            if m is None:
                sys.modules.pop(n, None)
            else:
                sys.modules[n] = m
