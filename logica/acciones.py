"""Acciones sobre espacios desde el panel (clic derecho): Libre, Mantenimiento y Reserva, según el rol.

- Libre: el vigilante libera un espacio ocupado o reservado; el monitoreo quita el mantenimiento; el administrador hace ambas.
- Mantenimiento: monitoreo y administrador.
- Reserva: vigilante y administrador (nombre y día; el espacio queda asignado).
Estudiantes y docentes no tienen menú. Cada función valida el permiso otra vez en el servidor: ocultar el menú no basta.
"""
from datetime import datetime

from datos.config import ROLES_MANTENIMIENTO, ROLES_REGISTRAN
from logica import mantenimiento, reservas

ETIQUETAS = {"libre": "Libre", "mantenimiento": "Mantenimiento", "reserva": "Reserva"}


def acciones_permitidas(rol):
    """Opciones del menú para un rol, en orden: [{'id', 'etiqueta'}]."""
    ids = []
    if rol in ROLES_REGISTRAN or rol in ROLES_MANTENIMIENTO:
        ids.append("libre")
    if rol in ROLES_MANTENIMIENTO:
        ids.append("mantenimiento")
    if rol in ROLES_REGISTRAN:
        ids.append("reserva")
    return [{"id": i, "etiqueta": ETIQUETAS[i]} for i in ids]


def _codigo(e):
    return f"{e['id'][0]}-{e['id'][1:]}"


def _corridas(ids):
    """Agrupa ids de una misma zona en tramos de números consecutivos: [(zona, desde, hasta)]."""
    por_zona = {}
    for i in ids:
        por_zona.setdefault(i[0], []).append(int(i[1:]))
    out = []
    for zona, nums in sorted(por_zona.items()):
        nums.sort()
        ini = prev = nums[0]
        for n in nums[1:]:
            if n != prev + 1:
                out.append((zona, ini, prev))
                ini = n
            prev = n
        out.append((zona, ini, prev))
    return out


def _quitar_mantenimiento_db(db, espacios_liberados):
    """Actualiza los registros de mantenimiento: cierra los afectados y deja activos los tramos que siguen bloqueados."""
    por_zona = {}
    for e in espacios_liberados:
        por_zona.setdefault(e["zona"], set()).add(int(e["id"][1:]))
    for m in db.obtener_mantenimientos_activos():
        quitar = por_zona.get(m["zona"], set())
        rango = set(range(m["desde"], m["hasta"] + 1))
        if not rango & quitar:
            continue
        db.finalizar_mantenimiento(m["id"])
        resto = sorted(rango - quitar)
        if resto:
            for _, d, h in _corridas([f"{m['zona']}{n:03d}" for n in resto]):
                db.crear_mantenimiento(m["zona"], d, h, m["motivo"], m["registrado_por"])


def aplicar(espacios, accion, ids, rol, usuario, db, extra=None, hoy=None):
    """Aplica una acción a los espacios `ids`. Devuelve (hechos, avisos): listas de frases para mostrar al usuario."""
    permitidas = {a["id"] for a in acciones_permitidas(rol)}
    if accion not in permitidas:
        return [], [f"Su rol no puede usar la opción «{ETIQUETAS.get(accion, accion)}»."]
    por_id = {e["id"]: e for e in espacios}
    elegidos = [por_id[i] for i in dict.fromkeys(ids) if i in por_id]
    if not elegidos:
        return [], ["Seleccione al menos un espacio."]
    hechos, avisos = [], []
    puede_registrar, puede_mantener = rol in ROLES_REGISTRAN, rol in ROLES_MANTENIMIENTO

    if accion == "libre":
        quitados = []
        for e in elegidos:
            if e.get("mantenimiento"):
                if puede_mantener:
                    e["mantenimiento"] = None
                    quitados.append(e)
                    hechos.append(f"{_codigo(e)}: mantenimiento terminado.")
                else:
                    avisos.append(f"{_codigo(e)} está en mantenimiento: solo monitoreo o el administrador pueden habilitarlo.")
            elif e.get("reserva"):
                if puede_registrar:
                    db.actualizar_estado_reserva(e["reserva"], "Cancelada")
                    db.registrar_evento("RESERVA", f"Reserva #{e['reserva']} liberada en {_codigo(e)} por {usuario}.")
                    e["reserva"], e["ocupado"] = None, False
                    hechos.append(f"{_codigo(e)}: reserva liberada.")
                else:
                    avisos.append(f"{_codigo(e)} tiene una reserva: solo el vigilante o el administrador pueden liberarla.")
            elif e["ocupado"]:
                if puede_registrar:
                    e["ocupado"] = False
                    hechos.append(f"{_codigo(e)}: quedó libre.")
                else:
                    avisos.append(f"{_codigo(e)} está ocupado: solo el vigilante o el administrador pueden liberarlo.")
            else:
                avisos.append(f"{_codigo(e)} ya estaba libre.")
        if quitados:
            _quitar_mantenimiento_db(db, quitados)
            db.registrar_evento("MANTENIMIENTO", f"{usuario} habilitó {len(quitados)} espacio(s) en mantenimiento.")

    elif accion == "mantenimiento":
        for zona, desde, hasta in _corridas([e["id"] for e in elegidos]):
            try:
                afectados = mantenimiento.poner(espacios, zona, desde, hasta, "Mantenimiento")
            except ValueError as err:
                avisos.append(str(err))
                continue
            if db.crear_mantenimiento(zona, desde, hasta, "Mantenimiento", usuario):
                db.registrar_evento("MANTENIMIENTO", f"Zona {zona}: {mantenimiento.texto_rango(desde, hasta)} en mantenimiento.")
                hechos.append(f"Zona {zona}: {len(afectados)} espacio(s) en mantenimiento.")
            else:
                mantenimiento.quitar(espacios, zona, desde, hasta)
                avisos.append("No se pudo guardar el mantenimiento en la base de datos.")

    elif accion == "reserva":
        extra = extra or {}
        nombre, fecha = (extra.get("nombre") or "").strip(), extra.get("fecha") or ""
        errores = reservas.validar_simple(nombre, fecha, hoy)
        if errores:
            return [], errores
        hoy_txt = hoy or datetime.now().strftime("%Y-%m-%d")
        for e in elegidos:
            if e["tipo"] not in reservas.TIPOS_RESERVABLES:
                avisos.append(f"{_codigo(e)}: los espacios de discapacidad, embarazadas y espera no se reservan.")
            elif e.get("mantenimiento") or e.get("reserva") or e["ocupado"]:
                avisos.append(f"{_codigo(e)} no está libre.")
            else:
                rid = db.crear_reserva_simple(nombre, fecha, e["zona"], e["id"], usuario)
                if not rid:
                    avisos.append(f"{_codigo(e)}: no se pudo guardar la reserva.")
                    continue
                if fecha == hoy_txt:
                    e["reserva"] = rid
                db.registrar_evento("RESERVA", f"Reserva #{rid}: «{nombre}», {reservas.dia_texto(fecha)}, espacio {_codigo(e)}.")
                hechos.append(f"{_codigo(e)} reservado para «{nombre}» ({reservas.dia_texto(fecha)}).")
    return hechos, avisos
