import random

import pytest

from datos.config import ZONAS, ZONA_MOTOS
from fuente_datos.simulador import crear_espacios, simular_paso
from interfaz.voz import frase_a_decir
from logica import reservas, vigilante
from logica import mantenimiento
from logica.asistente import responder
from logica.estadisticas import a_dataframe, hora_pico
from logica.estado import crear_estado
from logica.ocupacion import resumen_general, resumen_zona


def test_cupos_por_zona():
    esp = crear_espacios()
    for z, cfg in ZONAS.items():
        for tipo, n in cfg["cupos"].items():
            assert sum(1 for e in esp if e["zona"] == z and e["tipo"] == tipo) == n
    assert len({e["id"] for e in esp}) == len(esp)


def test_zona_d_es_de_motos():
    esp = crear_espacios()
    assert {e["tipo"] for e in esp if e["zona"] == ZONA_MOTOS} == {"moto"}


def test_totales_por_zona():
    esp = crear_espacios()
    totales = {z: sum(1 for e in esp if e["zona"] == z) for z in ZONAS}
    assert totales == {"A": 40, "B": 50, "C": 150, "D": 30, "E": 100, "F": 40}


def test_no_hay_espacios_de_docentes_ni_visitas():
    assert {e["tipo"] for e in crear_espacios()} <= {"normal", "moto", "discapacidad", "embarazada", "espera"}


def test_mantenimiento_bloquea_y_cuenta():
    esp = crear_espacios()
    antes = resumen_zona(esp, "C")["total"]
    ids = mantenimiento.poner(esp, "C", 13, 22, "Mantenimiento")      # 10 espacios generales
    assert len(ids) == 10
    r = resumen_zona(esp, "C")
    assert r["total"] == antes - 10 and r["mantenimiento"] == 10
    assert mantenimiento.rangos(esp, "C") == [("Mantenimiento", 13, 22)]
    assert mantenimiento.alertas(esp) == ["Zona C · espacios 13 al 22 en mantenimiento"]
    assert not any(e["ocupado"] for e in esp if e["id"] in ids)
    assert vigilante.registrar_entrada(esp, "C") not in ids
    assert mantenimiento.quitar(esp, "C", 13, 22) == 10
    assert mantenimiento.alertas(esp) == []


def test_mantenimiento_validaciones():
    esp = crear_espacios()
    with pytest.raises(ValueError):
        mantenimiento.poner(esp, "Z", 1, 2, "Mantenimiento")
    with pytest.raises(ValueError):
        mantenimiento.poner(esp, "A", 5, 2, "Mantenimiento")
    with pytest.raises(ValueError):
        mantenimiento.poner(esp, "A", 1, 41, "Mantenimiento")
    with pytest.raises(ValueError):
        mantenimiento.poner(esp, "A", 1, 2, "Otra cosa")
    mantenimiento.poner(esp, "A", 1, 4, "Construcción")
    with pytest.raises(ValueError):
        mantenimiento.poner(esp, "A", 3, 6, "Mantenimiento")           # se traslapa
    reservable = reservas.espacios_reservables(esp, "A")[0]
    reservas.marcar_reservado(esp, reservable["id"], 9)
    n = int(reservable["id"][1:])
    with pytest.raises(ValueError):
        mantenimiento.poner(esp, "A", n, n, "Mantenimiento")           # tiene reserva activa
    with pytest.raises(ValueError):
        reservas.marcar_reservado(esp, "A001", 1)                      # en mantenimiento


def test_zona_completa_en_mantenimiento_queda_cerrada():
    esp = crear_espacios()
    mantenimiento.poner(esp, "D", 1, 30, "Construcción")
    assert resumen_zona(esp, "D")["cerrada"] is True
    assert mantenimiento.alertas(esp) == ["Zona D · toda la zona en construcción"]
    assert resumen_general(esp)["moto_total"] == 0


def test_simulador_no_toca_reservas_ni_mantenimiento():
    esp = crear_espacios()
    reservado = next(e for e in esp if e["tipo"] == "normal")
    reservado.update(reserva=1, ocupado=False)
    mant = next(e for e in esp if e["tipo"] == "moto")
    mant.update(mantenimiento="Mantenimiento", ocupado=False)
    for _ in range(200):
        simular_paso(esp, 0.9, rng=random.Random(1))
    assert reservado["ocupado"] is False and reservado["reserva"] == 1
    assert mant["ocupado"] is False and mant["mantenimiento"]


def test_entrada_salida_categorias():
    esp = crear_espacios()
    for e in esp:
        e["ocupado"] = False
    assert vigilante.registrar_entrada(esp, "A", "discapacidad").startswith("A")
    assert resumen_zona(esp, "A")["especiales"]["discapacidad"] == (3, 4)
    assert vigilante.registrar_salida(esp, "A", "discapacidad") is not None
    assert vigilante.registrar_salida(esp, "A", "discapacidad") is None
    with pytest.raises(ValueError):
        vigilante.registrar_entrada(esp, "D", "embarazada")
    with pytest.raises(ValueError):
        vigilante.registrar_entrada(esp, "Z")


def test_motos_llenas():
    esp = crear_espacios()
    for e in esp:
        if e["tipo"] == "moto":
            e["ocupado"] = True
    assert resumen_general(esp)["moto_lleno"] is True
    assert "LLENA" in responder("motos", esp)


def test_reservas_cualquier_espacio_general_pero_no_accesibles():
    esp = crear_espacios()
    for e in esp:
        e["ocupado"] = False
    accesible = next(e for e in esp if e["tipo"] == "discapacidad")
    with pytest.raises(ValueError):
        reservas.marcar_reservado(esp, accesible["id"], 1)
    libre = reservas.espacios_reservables(esp, "A")[0]
    assert libre["tipo"] == "normal"
    reservas.marcar_reservado(esp, libre["id"], 5)
    assert libre["id"] not in [e["id"] for e in reservas.espacios_reservables(esp, "A")]
    with pytest.raises(ValueError):
        reservas.marcar_reservado(esp, libre["id"], 6)
    reservas.marcar_llegada(esp, libre["id"])
    assert libre["ocupado"]
    reservas.liberar(esp, libre["id"])
    assert not libre["ocupado"] and not libre["reserva"]


def test_reserva_moto_en_zona_d():
    esp = crear_espacios()
    assert reservas.zonas_para("Moto") == ["D"]
    assert all(e["tipo"] == "moto" for e in reservas.espacios_reservables(esp, "D"))


def datos_reserva(**kw):
    d = {"visitante": "Ana Pérez", "documento": "01234567-8", "telefono": "7777-8888", "vehiculo": "Carro",
         "placa": "P123456", "visita_a": "Decanatura", "motivo": "Reunión", "horas": 2, "espacio": "A011"}
    d.update(kw)
    return d


def test_validar_reserva():
    assert reservas.validar(datos_reserva()) == []
    assert reservas.validar(datos_reserva(visitante="A"))
    assert reservas.validar(datos_reserva(horas=9))
    assert reservas.validar(datos_reserva(placa="!"))
    assert reservas.validar(datos_reserva(espacio=None))
    assert reservas.validar(datos_reserva(telefono="12"))


def test_estado_eventos_una_vez():
    est = crear_estado()
    for e in est.espacios:
        if e["tipo"] == "moto":
            e["ocupado"] = True
    ev = est.eventos_nuevos()
    assert any("motocicletas lleno" in d for _, d in ev)
    assert est.eventos_nuevos() == []


def test_estado_avanza_con_minimo():
    est = crear_estado()
    assert est.avanzar(ahora=100.0) is True
    assert est.avanzar(ahora=100.5) is False
    assert est.avanzar(ahora=102.0) is True


def test_voz():
    from datos.config import FRASE_ALERTA
    assert frase_a_decir(True, False, (False, False), 100, 0) == FRASE_ALERTA
    assert "llenos" in FRASE_ALERTA.lower() and "vigilantes" in FRASE_ALERTA.lower()
    assert frase_a_decir(True, False, (True, False), 110, 100) == ""
    assert frase_a_decir(True, False, (True, False), 140, 100)
    assert "motocicletas" in frase_a_decir(False, True, (False, False), 100, 0)


def test_asistente():
    esp = crear_espacios()
    assert "Zona B" in responder("¿Cómo está la zona B?", esp)
    assert "discapacidad" in responder("espacios para discapacitados", esp)
    assert "embarazadas" in responder("embarazadas", esp)
    assert "reservados" in responder("reservar visita", esp)
    mantenimiento.poner(esp, "B", 1, 4, "Mantenimiento")
    assert "Zona B" in responder("hay mantenimiento?", esp)
    assert "Autos" in responder("cuantos espacios libres hay", esp)
    assert "no entendí" in responder("xyzzy", esp).lower()


def test_estadisticas():
    df = a_dataframe([{"hora": "2026-11-28 08:00:00", "ocupados": 50, "total": 100},
                      {"hora": "2026-11-28 09:00:00", "ocupados": 90, "total": 100}])
    assert hora_pico(df) == (9, 90.0)
    assert hora_pico(a_dataframe([])) is None


def test_asistente_con_tono_alegre_y_palabras_clave():
    esp = crear_espacios()
    for _ in range(30):                                   # las aperturas y cierres son aleatorios: las cifras no deben faltar nunca
        assert "libres de" in responder("cuántos espacios libres hay", esp)
    assert responder("gracias", esp)
    assert "tip" in responder("dame un tip", esp).lower()
    assert responder("hola", esp).startswith("¡Hola!")
    for _ in range(20):                                   # la despedida cambia al azar: se evalúa cada respuesta completa
        adios = responder("adiós", esp)
        assert "Hasta" in adios or "Nos vemos" in adios


def test_la_voz_elige_voz_en_espanol_y_habla_por_frases():
    from interfaz.voz import html_voz
    js = html_voz(1, "¡Hola! ¿Cómo estás?")
    assert "getVoices" in js and "pitch" in js and "es-MX" in js and "Hola" in js
    assert html_voz(1, "") .count("speak(u)") == 1          # el script existe pero sale si no hay texto
