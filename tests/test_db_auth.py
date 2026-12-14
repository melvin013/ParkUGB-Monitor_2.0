import pytest

from datos import db
from logica import auth


def test_sembrar_y_login(bd):
    auth.sembrar_usuarios()
    assert db.contar_usuarios() == 5
    cuenta, err = auth.autenticar("admin", "Admin123", "administrador")
    assert err is None and cuenta["rol"] == "administrador"
    assert auth.autenticar("admin", "mala")[0] is None
    assert auth.autenticar("admin", "Admin123", "estudiante")[0] is None
    assert auth.autenticar("nadie", "x")[0] is None


def test_hash_no_es_texto_plano(bd):
    auth.sembrar_usuarios()
    u = db.obtener_usuario("admin")
    assert "Admin123" not in u["hash"] and len(u["salt"]) == 32


def test_crear_cuenta_y_desactivar(bd):
    auth.crear_usuario("maria", "María López", "vigilante", "clave123")
    with pytest.raises(ValueError):
        auth.crear_usuario("maria", "María López", "vigilante", "clave123")
    with pytest.raises(ValueError):
        auth.crear_usuario("x", "M", "otro", "1")
    db.actualizar_activo("maria", False)
    assert "desactivada" in auth.autenticar("maria", "clave123")[1]
    db.actualizar_activo("maria", True)
    auth.cambiar_password("maria", "nueva456")
    assert auth.autenticar("maria", "nueva456")[0]
    with pytest.raises(ValueError):
        auth.cambiar_password("maria", "123")


def test_reservas_en_bd(bd):
    d = {"visitante": "Ana", "documento": "123456", "telefono": "", "vehiculo": "Moto", "placa": "M12345",
         "visita_a": "Registro", "motivo": "Trámite", "zona": "D", "espacio": "D071", "horas": 1, "vigilante": "Vig"}
    rid = db.crear_reserva(d)
    assert rid == 1 and len(db.obtener_reservas_activas()) == 1
    db.actualizar_estado_reserva(rid, "Finalizada")
    assert db.obtener_reservas_activas() == [] and len(db.obtener_reservas()) == 1


def test_historial_y_eventos(bd):
    db.guardar_historial(10, 100)
    db.registrar_evento("INFO", "x")
    assert len(db.obtener_historial()) == 1 and len(db.obtener_eventos()) == 1
    db.limpiar_historial()
    assert db.obtener_historial() == []


def test_mantenimientos_en_bd(bd):
    mid = db.crear_mantenimiento("C", 1, 4, "Mantenimiento", "Admin")
    assert mid == 1 and len(db.obtener_mantenimientos_activos()) == 1
    from logica.estado import crear_estado
    est = crear_estado((), db.obtener_mantenimientos_activos())
    assert sum(1 for e in est.espacios if e["mantenimiento"]) == 4
    db.finalizar_mantenimiento(mid)
    assert db.obtener_mantenimientos_activos() == [] and db.obtener_mantenimientos()[0]["estado"] == "Finalizado"
