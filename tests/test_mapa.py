"""Pruebas del mapa ilustrado del campus: cada espacio tiene su lugar, su código y su color."""
from datos import mapa
from datos.config import ZONAS
from fuente_datos.simulador import crear_espacios
from interfaz.componentes import html_slot
from interfaz.mapa_svg import html_mapa


def test_cada_espacio_tiene_posicion_y_el_mapa_cuadra_con_la_configuracion():
    esp, pos = crear_espacios(), mapa.posiciones()
    assert {e["id"] for e in esp} == set(pos)
    assert set(mapa.BLOQUES) == set(ZONAS) == set(mapa.ETIQUETAS)
    for p in pos.values():
        assert 0 < p["x"] < mapa.ANCHO and 0 < p["y"] < mapa.ALTO


def test_los_espacios_no_se_encimen():
    ps = list(mapa.posiciones().values())
    por_zona = {}
    for p in ps:
        por_zona.setdefault(p["zona"], []).append(p)
    for lista in por_zona.values():
        for i, a in enumerate(lista):
            for b in lista[i + 1:]:
                assert abs(a["x"] - b["x"]) >= min(a["w"], b["w"]) - 0.01 or abs(a["y"] - b["y"]) >= min(a["h"], b["h"]) - 0.01


def test_zonas_de_distinto_tipo_no_se_solapan():
    zonas = list(mapa.BLOQUES)
    for i, a in enumerate(zonas):
        for b in zonas[i + 1:]:
            x1, y1, w1, h1 = mapa.recinto(a)
            x2, y2, w2, h2 = mapa.recinto(b)
            assert x1 + w1 <= x2 or x2 + w2 <= x1 or y1 + h1 <= y2 or y2 + h2 <= y1, (a, b)


def test_codigos_legibles():
    assert mapa.codigo("C017") == "C-017" and mapa.codigo("A001") == "A-001"


def test_html_mapa_general_y_ampliado():
    esp = crear_espacios()
    esp[0]["ocupado"], esp[1]["ocupado"], esp[1]["mantenimiento"] = False, False, "Limpieza"
    general = html_mapa(esp)
    assert "Mapa del campus" in general and "A-001 · libre" in general and "A-002 · en limpieza" in general
    assert "Edificio Hugo Lindo" in general
    zoom = html_mapa(esp, "E")
    assert "Zona E ampliada" in zoom and ">001<" in zoom and zoom.count('class="mapa"') == 1
    assert "A-001" in html_slot(esp[0])


def test_vista_ampliada_encuadra_la_zona():
    for z in ZONAS:
        x, y, w, h = mapa.vista_zona(z)
        rx, ry, rw, rh = mapa.recinto(z)
        assert x <= rx and y <= ry and x + w >= rx + rw and y + h >= ry + rh


def test_iconos_propios_en_lugar_de_emojis():
    import re
    from interfaz import iconos
    from interfaz.componentes import html_banner, html_kpis, html_zona
    emoji = re.compile("[\U0001F300-\U0001FAFF☀-➿⬀-⯿]")
    esp = crear_espacios()
    esp[0]["mantenimiento"] = "Limpieza"
    for z in ZONAS:
        assert not emoji.search(html_zona(esp, z))
    assert not emoji.search(html_banner(esp) + html_kpis(esp) + html_mapa(esp) + html_mapa(esp, "A"))
    assert all(n in iconos.ICONOS for n in iconos.ICONOS_BOTONES.values())
    assert "i-accesible" in html_mapa(esp)
