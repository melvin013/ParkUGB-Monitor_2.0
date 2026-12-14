"""Estado compartido de los espacios. Todos los usuarios conectados ven el mismo estado."""
import threading
import time
from collections import deque

from datos.config import ESCENARIOS
from fuente_datos.simulador import crear_espacios, simular_paso
from logica.analisis import tomar_muestra
from logica.ocupacion import resumen_general, zonas_llenas


class Estado:
    def __init__(self, espacios):
        self.espacios = espacios
        self.lock = threading.RLock()
        self.simulando = True
        self.escenario = "Flujo normal"
        self.ultimo_paso = 0.0
        self.ultimo_historial = 0.0
        self.ultima_sync_reservas = 0.0
        self.muestras = deque(maxlen=90)       # tendencia reciente de espacios libres por zona (ver logica/analisis.py)
        self.muestras.append(tomar_muestra(espacios, time.time()))
        self._marcar_base()

    def _marcar_base(self):
        g = resumen_general(self.espacios)
        self._zonas_llenas, self._lleno, self._moto_lleno = zonas_llenas(self.espacios), g["lleno"], g["moto_lleno"]

    def avanzar(self, ahora=None, minimo=1.5):
        """Avanza la simulación, como máximo una vez cada `minimo` segundos aunque haya varias sesiones."""
        ahora = time.time() if ahora is None else ahora
        with self.lock:
            if not self.simulando or ahora - self.ultimo_paso < minimo:
                return False
            simular_paso(self.espacios, ESCENARIOS[self.escenario])
            self.ultimo_paso = ahora
            self.muestras.append(tomar_muestra(self.espacios, ahora))
            return True

    def eventos_nuevos(self):
        """Devuelve los cambios importantes desde la última consulta: [(tipo, detalle)]. Cada uno sale una sola vez."""
        with self.lock:
            g, llenas, eventos = resumen_general(self.espacios), zonas_llenas(self.espacios), []
            eventos += [("ALERTA", f"La zona {z} se llenó.") for z in sorted(llenas - self._zonas_llenas)]
            eventos += [("INFO", f"La zona {z} volvió a tener espacio.") for z in sorted(self._zonas_llenas - llenas)]
            if g["lleno"] and not self._lleno:
                eventos.append(("ALERTA", "Parqueo de autos lleno. Avisar a los vigilantes y activar la zona de espera."))
            if not g["lleno"] and self._lleno:
                eventos.append(("INFO", "Se liberó un espacio; el parqueo de autos ya no está lleno."))
            if g["moto_lleno"] and not self._moto_lleno:
                eventos.append(("ALERTA", "Parqueo de motocicletas lleno. Avisar a los vigilantes."))
            if not g["moto_lleno"] and self._moto_lleno:
                eventos.append(("INFO", "Se liberó un espacio en el parqueo de motocicletas."))
            self._zonas_llenas, self._lleno, self._moto_lleno = llenas, g["lleno"], g["moto_lleno"]
            return eventos

    def toca_historial(self, intervalo, ahora=None):
        ahora = time.time() if ahora is None else ahora
        with self.lock:
            if ahora - self.ultimo_historial < intervalo:
                return False
            self.ultimo_historial = ahora
            return True

    def reiniciar(self, reservas_activas=(), mantenimientos=()):
        with self.lock:
            self.espacios[:] = crear_espacios()
            _aplicar_reservas(self.espacios, reservas_activas)
            _aplicar_mantenimientos(self.espacios, mantenimientos)
            self.muestras.clear()
            self._marcar_base()


def _aplicar_reservas(espacios, reservas, hoy=None):
    """Marca los espacios con reserva vigente hoy (las reservas sin día se consideran de hoy)."""
    hoy = hoy or time.strftime("%Y-%m-%d")
    por_id = {e["id"]: e for e in espacios}
    for r in reservas:
        if r.get("fecha") and r["fecha"] != hoy:
            continue
        e = por_id.get(r["espacio"])
        if e and e["tipo"] in ("normal", "moto"):
            e["reserva"], e["ocupado"] = r["id"], r["estado"] == "En curso"


def sincronizar_reservas(estado, reservas_activas, hoy=None):
    """Pone las reservas del día en el mapa y quita las que ya no corresponden (otro día, canceladas).
    Devuelve los ids de las reservas que quedaron vencidas (de días anteriores) para marcarlas como finalizadas."""
    hoy = hoy or time.strftime("%Y-%m-%d")
    vigentes = {r["id"]: r for r in reservas_activas if not r.get("fecha") or r["fecha"] == hoy}
    vencidas = [r["id"] for r in reservas_activas if r.get("fecha") and r["fecha"] < hoy]
    with estado.lock:
        for e in estado.espacios:
            if e.get("reserva") and e["reserva"] not in vigentes:
                e["reserva"] = None
        por_id = {e["id"]: e for e in estado.espacios}
        for r in vigentes.values():
            e = por_id.get(r["espacio"])
            if (r["estado"] == "Reservada" and e and e["tipo"] in ("normal", "moto") and not e.get("reserva")
                    and not e.get("mantenimiento") and not e["ocupado"]):
                e["reserva"] = r["id"]
    return vencidas


def _aplicar_mantenimientos(espacios, mantenimientos):
    for m in mantenimientos:
        for e in espacios:
            if e["zona"] == m["zona"] and m["desde"] <= int(e["id"][1:]) <= m["hasta"]:
                e["mantenimiento"], e["ocupado"] = m["motivo"], False


def crear_estado(reservas_activas=(), mantenimientos=()):
    espacios = crear_espacios()
    _aplicar_reservas(espacios, reservas_activas)
    _aplicar_mantenimientos(espacios, mantenimientos)
    return Estado(espacios)
