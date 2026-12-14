"""Páginas de la aplicación. Cada función dibuja una pestaña; la lógica vive en el paquete logica/."""
import time
from datetime import date, datetime, time as hora_t

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from datos import db
from datos import mapa as mapa_datos
from datos.mapa import codigo
from datos.config import (ANTICIPACION_BUS, INTERVALO_HISTORIAL, LUGARES_BUSES, MINUTOS_ABORDAJE, ROLES_EXCURSIONES, MOTIVOS_MANTENIMIENTO, REPETIR_CADA, ROLES, ROLES_MANTENIMIENTO,
                          ROLES_REGISTRAN, ZONA_ESPERA, ZONAS)
from interfaz.componentes import (html_analisis, html_excursiones_hoy, html_zonas_interactivas, html_banner, html_bot_animado, html_kpis, html_leyenda, html_topbar, html_zona)
from interfaz import espacios_menu
from interfaz.mapa_svg import html_mapa
from interfaz.voz import frase_a_decir, html_voz
from logica import auth, mantenimiento, reservas, vigilante
from logica import acciones as acc
from logica import excursiones as exc
from logica.estado import sincronizar_reservas
from logica import analisis
from logica.asistente import SUGERENCIAS, INTENCIONES, analizar
from logica.estadisticas import a_dataframe, hora_pico, ocupacion_por_hora
from logica.ocupacion import resumen_general, resumen_zona

ESTADOS_RESERVA = ("Reservada", "En curso", "Finalizada", "Cancelada")


# ---------- voz y mascota ----------
def hablar(texto):
    st.session_state["voz"] = {"id": time.time_ns(), "texto": texto}


def mostrar_voz():
    voz = st.session_state.setdefault("voz", {"id": 0, "texto": ""})
    components.html(html_voz(voz["id"], voz["texto"]), height=0)


def mostrar_bot(pequeno=False):
    components.html(html_bot_animado(pequeno), height=95 if pequeno else 170)


# ---------- panel en vivo ----------
def pagina_panel(estado, cuenta, voz_activa):
    """Se ejecuta como fragmento cada 2 s: avanza el estado compartido, guarda eventos y habla."""
    ahora = time.time()
    estado.avanzar(ahora)
    for tipo, detalle in estado.eventos_nuevos():
        db.registrar_evento(tipo, detalle)
    if ahora - getattr(estado, "ultima_sync_reservas", 0) > 30:             # reservas por día: se activan y vencen solas
        estado.ultima_sync_reservas = ahora
        for rid in sincronizar_reservas(estado, db.obtener_reservas_activas()):
            db.actualizar_estado_reserva(rid, "Finalizada")
    if ahora - st.session_state.get("pico_t", 0) > 30:        # la hora pico del historial se recalcula cada 30 s
        st.session_state["hora_pico"] = hora_pico(a_dataframe(db.obtener_historial(500)))
        st.session_state["pico_t"] = ahora
    with estado.lock:
        g = resumen_general(estado.espacios)
        if estado.toca_historial(INTERVALO_HISTORIAL, ahora):
            db.guardar_historial(g["ocupados"], g["total"])
        html_zonas = {z: html_zona(estado.espacios, z) for z in ZONAS}
        cabecera = html_kpis(estado.espacios) + html_banner(estado.espacios)
        tendencias = html_analisis(estado.espacios, estado.muestras, st.session_state.get("hora_pico"))
    st.markdown(html_topbar(datetime.now().strftime("%H:%M:%S"), cuenta["nombre"], cuenta["rol"]), unsafe_allow_html=True)
    st.markdown(cabecera, unsafe_allow_html=True)
    hoy = datetime.now().strftime("%Y-%m-%d")
    excursiones = db.obtener_excursiones(hoy)
    st.markdown(html_excursiones_hoy(excursiones, datetime.now()), unsafe_allow_html=True)
    opciones_mapa = ["", *mapa_datos.BLOQUES, mapa_datos.ZONA_CALLE]
    zona_mapa = st.radio("Mapa del campus", opciones_mapa, horizontal=True, key="mapa_zona",
                         format_func=lambda z: "Todo el campus" if not z else "Calle · abordaje y buses" if z == mapa_datos.ZONA_CALLE
                         else f"Zona {z} · {mapa_datos.NOMBRES_CORTOS[z]}", label_visibility="collapsed")
    with estado.lock:
        st.markdown(html_mapa(estado.espacios, zona_mapa if zona_mapa in opciones_mapa and zona_mapa else None, excursiones), unsafe_allow_html=True)
    st.markdown(html_leyenda(), unsafe_allow_html=True)
    st.markdown(tendencias, unsafe_allow_html=True)
    opciones_menu = acc.acciones_permitidas(cuenta["rol"])
    if opciones_menu:                       # vigilante, monitoreo y administrador: seleccionar y clic derecho sobre cada espacio
        _mensajes_menu()
        with estado.lock:
            html_interactivo = html_zonas_interactivas(estado.espacios)
        if _procesar_menu(espacios_menu.mostrar(html_interactivo, opciones_menu, key="menu_espacios"), estado, cuenta):
            st.rerun(scope="fragment")
    else:
        normales = [z for z in ZONAS if z != ZONA_ESPERA]
        for i in range(0, len(normales), 2):
            for col, z in zip(st.columns(2), normales[i:i + 2]):
                col.markdown(html_zonas[z], unsafe_allow_html=True)
        st.markdown(html_zonas[ZONA_ESPERA], unsafe_allow_html=True)
    eventos = db.obtener_eventos(5)
    if eventos:
        st.markdown('<div class="alertas"><b>Últimas alertas</b><br>' + "<br>".join(
            f"{e['hora'][11:]} · {e['tipo']} · {e['detalle']}" for e in eventos) + "</div>", unsafe_allow_html=True)
    previo = st.session_state.get("prev_lleno", (False, False))
    frase = frase_a_decir(g["lleno"], g["moto_lleno"], previo, ahora, st.session_state.get("ultima_voz", 0), REPETIR_CADA)
    if voz_activa and frase:
        hablar(frase)
        st.session_state["ultima_voz"] = ahora
    st.session_state["prev_lleno"] = (g["lleno"], g["moto_lleno"])
    mostrar_voz()


def _procesar_menu(valor, estado, cuenta):
    """Aplica la opción elegida en el menú de clic derecho (una sola vez por `nonce`). Devuelve True si hizo algo."""
    if not valor or not isinstance(valor, dict) or valor.get("nonce") == st.session_state.get("menu_nonce"):
        return False
    st.session_state["menu_nonce"] = valor.get("nonce")
    with estado.lock:
        hechos, avisos = acc.aplicar(estado.espacios, valor.get("accion"), valor.get("ids") or [], cuenta["rol"], cuenta["nombre"], db,
                                     extra={"nombre": valor.get("nombre"), "fecha": valor.get("fecha")})
    st.session_state["menu_msg"] = (hechos, avisos, time.time())
    return True


def _mensajes_menu():
    """Muestra unos segundos el resultado de la última acción del menú."""
    hechos, avisos, cuando = st.session_state.get("menu_msg", ([], [], 0))
    if time.time() - cuando > 12:
        return
    if hechos:
        st.success(" · ".join(hechos))
    for a in avisos:
        st.warning(a)


# ---------- vigilantes ----------
def pagina_vigilantes(estado, cuenta):
    st.subheader("Registro de entradas y salidas")
    st.caption("Use esta pestaña cuando el sensor no detecte un vehículo o para registrar manualmente un movimiento.")
    c1, c2 = st.columns(2)
    zona = c1.selectbox("Zona", list(ZONAS), format_func=lambda z: f"{z} · {ZONAS[z]['nombre']}", key="vig_zona")
    cats = ["general"] + [t for t in ("discapacidad", "embarazada") if ZONAS[zona]["cupos"].get(t)]
    etiquetas = {"general": "General", "discapacidad": "Discapacidad", "embarazada": "Embarazada"}
    categoria = c2.selectbox("Categoría", cats, format_func=etiquetas.get, key="vig_cat")
    b1, b2 = st.columns(2)
    for boton, accion, texto in ((b1, vigilante.registrar_entrada, "entrada"), (b2, vigilante.registrar_salida, "salida")):
        if boton.button(f"Registrar {texto}", use_container_width=True, key=f"vig_{texto}"):
            with estado.lock:
                try:
                    esp = accion(estado.espacios, zona, categoria)
                except ValueError as err:
                    st.error(str(err))
                    esp = False
            if esp:
                db.registrar_evento("MANUAL", f"{cuenta['nombre']} registró {texto} en {esp} ({etiquetas[categoria]}).")
                st.success(f"{texto.capitalize()} registrada en el espacio {esp}.")
            elif esp is None:
                st.warning("No hay espacios libres en esa categoría." if texto == "entrada" else "No hay vehículos registrados en esa categoría.")
    with estado.lock:
        r = resumen_zona(estado.espacios, zona)
    st.info(f"Zona {zona}: {r['libres']} libres de {r['total']} ({r['pct']}% ocupada).")


# ---------- reservas de visitas ----------
def pagina_reservas(estado, cuenta):
    puede = cuenta["rol"] in ROLES_REGISTRAN
    st.subheader("Reservas de parqueo")
    st.caption("Solo se registra el nombre y el día: el sistema asigna el parqueo. Ejemplo: «Visita del Ministerio de Educación», martes 1. "
               "También se puede reservar con clic derecho sobre un espacio en el panel.")
    hoy = datetime.now().strftime("%Y-%m-%d")
    if puede:
        c1, c2 = st.columns([2, 1])
        nombre = c1.text_input("Nombre de la reserva", key="res_nombre", placeholder="Visita del Ministerio de Educación")
        dia = c2.date_input("Día", value=date.today(), min_value=date.today(), key="res_dia")
        c3, c4 = st.columns([2, 1])
        zonas_res = [z for z in ZONAS if ZONAS[z]["vehiculo"] != "espera"]
        zona = c3.selectbox("Zona", zonas_res, format_func=lambda z: f"{z} · {ZONAS[z]['nombre']}", key="res_zona")
        cantidad = c4.number_input("Cantidad de espacios", 1, 20, 1, key="res_cantidad")
        if st.button("Reservar", key="res_guardar", type="primary", use_container_width=True):
            fecha = dia.strftime("%Y-%m-%d") if hasattr(dia, "strftime") else str(dia)
            errores = reservas.validar_simple(nombre, fecha, hoy)
            if errores:
                for e in errores:
                    st.error(e)
            else:
                ya = {r["espacio"] for r in db.obtener_reservas_activas() if (r.get("fecha") or hoy) == fecha}
                with estado.lock:
                    elegidos = reservas.asignar(estado.espacios, zona, int(cantidad), ya, solo_libres=fecha == hoy)
                    if len(elegidos) < int(cantidad):
                        st.error(f"En la zona {zona} solo hay {len(elegidos)} espacio(s) disponibles ese día. Elija otra zona o menos espacios.")
                    else:
                        hechos = []
                        for eid in elegidos:
                            rid = db.crear_reserva_simple(nombre.strip(), fecha, zona, eid, cuenta["nombre"])
                            if rid:
                                if fecha == hoy:
                                    reservas.marcar_reservado(estado.espacios, eid, rid)
                                db.registrar_evento("RESERVA", f"Reserva #{rid}: «{nombre.strip()}», {reservas.dia_texto(fecha)}, espacio {codigo(eid)}.")
                                hechos.append(codigo(eid))
                        if hechos:
                            st.success(f"Reservado: «{nombre.strip()}», {reservas.dia_texto(fecha)}. Parqueo asignado: {', '.join(hechos)}.")
                        else:
                            st.error("No se pudo guardar la reserva en la base de datos.")
        _gestionar_reservas(estado)
    registro = db.obtener_reservas()
    st.markdown("#### Registro de reservas")
    if not registro:
        st.info("Aún no hay reservas registradas.")
        return
    tabla = pd.DataFrame([{"Día": reservas.dia_texto(r.get("fecha") or r["creada"][:10]), "Nombre": r["visitante"], "Parqueo": codigo(r["espacio"]),
                           "Zona": r["zona"], "Registró": r["vigilante"], "Estado": r["estado"]} for r in registro])
    filtro = st.multiselect("Filtrar por estado", ESTADOS_RESERVA, default=list(ESTADOS_RESERVA), key="res_filtro")
    tabla = tabla[tabla["Estado"].isin(filtro)]
    st.dataframe(tabla, use_container_width=True, hide_index=True)
    st.download_button("Descargar CSV", tabla.to_csv(index=False).encode("utf-8"), "reservas.csv", "text/csv")


def _gestionar_reservas(estado):
    activas = [r for r in db.obtener_reservas_activas()]
    st.markdown("#### Cancelar una reserva")
    if not activas:
        st.caption("No hay reservas activas.")
        return
    opciones = {r["id"]: f"#{r['id']} · {r['visitante']} · {codigo(r['espacio'])} · {reservas.dia_texto(r.get('fecha') or r['creada'][:10])}" for r in activas}
    rid = st.selectbox("Reserva", list(opciones), format_func=opciones.get, key="res_gest")
    actual = next(r for r in activas if r["id"] == rid)
    if st.button("Cancelar reserva", key="res_cancelar", use_container_width=True):
        with estado.lock:
            for e in estado.espacios:
                if e["id"] == actual["espacio"] and e.get("reserva") == rid:
                    e["reserva"] = None
        db.actualizar_estado_reserva(rid, "Cancelada")
        db.registrar_evento("RESERVA", f"Reserva #{rid} cancelada.")
        st.rerun()


# ---------- mantenimiento / construcción ----------
def pagina_mantenimiento(estado, cuenta):
    st.subheader("Mantenimiento y construcción")
    st.caption("Los espacios marcados se bloquean, salen en amarillo con la leyenda «en mantenimiento» y dejan de contarse "
               "como disponibles en el panel. También se puede seleccionar espacios en el panel y usar clic derecho → Mantenimiento.")
    puede = cuenta["rol"] in ROLES_MANTENIMIENTO
    if puede:
        c1, c2 = st.columns([2, 1])
        zona = c1.selectbox("Zona", list(ZONAS), format_func=lambda z: f"{z} · {ZONAS[z]['nombre']}", key="man_zona")
        motivo = c2.selectbox("Motivo", MOTIVOS_MANTENIMIENTO, key="man_motivo")
        with estado.lock:
            total = mantenimiento.total_zona(estado.espacios, zona)
        d, h = st.columns(2)
        desde = d.number_input("Desde el espacio N.º", 1, total, 1, key=f"man_desde_{zona}")
        hasta = h.number_input("Hasta el espacio N.º", 1, total, min(4, total), key=f"man_hasta_{zona}")
        st.caption(f"La zona {zona} tiene {total} espacios (números 1 al {total}). Ejemplo: del 1 al 4 deja cuatro espacios fuera de servicio.")
        if st.button("Poner en mantenimiento", key="man_poner", type="primary", use_container_width=True):
            with estado.lock:
                try:
                    ids = mantenimiento.poner(estado.espacios, zona, int(desde), int(hasta), motivo)
                    mid = db.crear_mantenimiento(zona, int(desde), int(hasta), motivo, cuenta["nombre"])
                    if mid:
                        db.registrar_evento("MANTENIMIENTO", f"Zona {zona}: {mantenimiento.texto_rango(int(desde), int(hasta))} en {motivo.lower()}.")
                        st.success(f"{len(ids)} espacios de la zona {zona} quedaron en {motivo.lower()}.")
                    else:
                        mantenimiento.quitar(estado.espacios, zona, int(desde), int(hasta))
                        st.error("No se pudo guardar en la base de datos.")
                except ValueError as err:
                    st.error(str(err))
        activos = db.obtener_mantenimientos_activos()
        st.markdown("#### Terminar un mantenimiento")
        if activos:
            op = {m["id"]: f"#{m['id']} · Zona {m['zona']} · {mantenimiento.texto_rango(m['desde'], m['hasta'])} · {m['motivo']}" for m in activos}
            mid = st.selectbox("Mantenimiento activo", list(op), format_func=op.get, key="man_sel")
            if st.button("Finalizar y habilitar los espacios", key="man_finalizar", use_container_width=True):
                m = next(x for x in activos if x["id"] == mid)
                with estado.lock:
                    n = mantenimiento.quitar(estado.espacios, m["zona"], m["desde"], m["hasta"])
                db.finalizar_mantenimiento(mid)
                db.registrar_evento("MANTENIMIENTO", f"Zona {m['zona']}: {n} espacios habilitados de nuevo.")
                st.rerun()
        else:
            st.caption("No hay mantenimientos activos.")
    else:
        with estado.lock:
            al = mantenimiento.alertas(estado.espacios)
        for a in al:
            st.warning(a)
        if not al:
            st.info("No hay espacios en mantenimiento.")
    historial = db.obtener_mantenimientos()
    if historial:
        st.markdown("#### Registro de mantenimientos")
        st.dataframe(pd.DataFrame(historial), use_container_width=True, hide_index=True)


# ---------- excursiones ----------
def _hhmm(valor):
    return valor.strftime("%H:%M") if hasattr(valor, "strftime") else str(valor)


def pagina_excursiones(estado, cuenta):
    st.subheader("Excursiones y buses")
    st.caption(f"Los buses de las excursiones se estacionan en la calle de la universidad, en la bahía con lugar para {LUGARES_BUSES} buses "
               f"(desde {ANTICIPACION_BUS} minutos antes de la salida hasta el regreso). La misma calle tiene una bahía de abordaje para que "
               f"Uber y taxi dejen a los estudiantes en máximo {MINUTOS_ABORDAJE} minutos. Las motos quedan solo dentro del campus (zona D).")
    hoy = datetime.now().strftime("%Y-%m-%d")
    todas = db.obtener_excursiones(hoy)
    if cuenta["rol"] in ROLES_EXCURSIONES:
        st.markdown("#### Registrar una excursión")
        c1, c2 = st.columns(2)
        destino = c1.text_input("Destino", key="exc_destino", placeholder="Ej.: Parque arqueológico Tazumal")
        asignatura = c2.text_input("Asignatura o motivo (opcional)", key="exc_asignatura")
        c3, c4, c5 = st.columns(3)
        fecha = c3.date_input("Fecha", value=date.today(), min_value=date.today(), key="exc_fecha")
        salida = c4.time_input("Hora de salida", value=hora_t(7, 0), key="exc_salida")
        regreso = c5.time_input("Hora de regreso", value=hora_t(15, 0), key="exc_regreso")
        c6, c7 = st.columns(2)
        buses = c6.selectbox("Cantidad de buses", list(range(1, LUGARES_BUSES + 1)), key="exc_buses")
        estudiantes = c7.number_input("Estudiantes que irán", 1, 300, 40, key="exc_estudiantes")
        notas = st.text_area("Notas para los vigilantes (opcional)", key="exc_notas", placeholder="Ej.: los buses llegan juntos por la calle principal")
        if st.button("Guardar excursión", key="exc_guardar", type="primary", use_container_width=True):
            d = {"docente": cuenta["nombre"], "usuario": cuenta["usuario"], "destino": (destino or "").strip(), "asignatura": (asignatura or "").strip(),
                 "fecha": fecha.strftime("%Y-%m-%d") if hasattr(fecha, "strftime") else str(fecha), "hora_salida": _hhmm(salida),
                 "hora_regreso": _hhmm(regreso), "buses": int(buses), "estudiantes": int(estudiantes), "notas": (notas or "").strip()}
            errores = exc.validar(d, todas, hoy)
            if errores:
                for e in errores:
                    st.error(e)
            elif db.crear_excursion(d):
                db.registrar_evento("EXCURSIÓN", f"{d['docente']} programó una excursión a {d['destino']} el {d['fecha']} "
                                                 f"({d['hora_salida']}–{d['hora_regreso']}, {d['buses']} bus(es)).")
                st.success(f"Excursión a {d['destino']} registrada para el {d['fecha']}. Vigilantes y monitoreo ya pueden verla.")
                todas = db.obtener_excursiones(hoy)
            else:
                st.error("No se pudo guardar en la base de datos.")
    proximas = exc.proximas(todas, hoy)
    de_hoy = exc.de_hoy(todas, hoy)
    st.markdown("#### Hoy")
    if de_hoy:
        for e in de_hoy:
            st.info(exc.texto(e) + (f" · Nota: {e['notas']}" if e.get("notas") else ""))
    else:
        st.caption("No hay excursiones programadas para hoy.")
    st.markdown("#### Próximas excursiones")
    if proximas:
        tabla = pd.DataFrame([{"Fecha": e["fecha"], "Salida": e["hora_salida"], "Regreso": e["hora_regreso"], "Destino": e["destino"],
                               "Asignatura": e["asignatura"], "Buses": e["buses"], "Estudiantes": e["estudiantes"], "Docente": e["docente"],
                               "Notas": e["notas"]} for e in proximas])
        st.dataframe(tabla, use_container_width=True, hide_index=True)
    else:
        st.caption("No hay excursiones programadas en los próximos 14 días.")
    cancelables = [e for e in todas if e["estado"] == "Programada" and (cuenta["rol"] == "administrador" or e["usuario"] == cuenta["usuario"])]
    if cancelables and cuenta["rol"] in ROLES_EXCURSIONES:
        st.markdown("#### Cancelar una excursión")
        op = {e["id"]: f"#{e['id']} · {e['destino']} · {e['fecha']} {e['hora_salida']}" for e in cancelables}
        eid = st.selectbox("Excursión", list(op), format_func=op.get, key="exc_sel")
        if st.button("Cancelar excursión", key="exc_cancelar", use_container_width=True):
            e = next(x for x in cancelables if x["id"] == eid)
            db.actualizar_estado_excursion(eid, "Cancelada")
            db.registrar_evento("EXCURSIÓN", f"{cuenta['nombre']} canceló la excursión a {e['destino']} del {e['fecha']}.")
            st.rerun()


# ---------- historial ----------
def pagina_historial(estado, cuenta):
    st.subheader("Historial de ocupación")
    df = a_dataframe(db.obtener_historial(500))
    if df.empty:
        st.info("Todavía no hay registros. Se guardan automáticamente mientras la simulación está activa.")
    else:
        pico = hora_pico(df)
        c1, c2, c3 = st.columns(3)
        c1.metric("Registros", len(df))
        c2.metric("Ocupación media", f"{df['pct'].mean():.1f}%")
        c3.metric("Hora pico", f"{pico[0]:02d}:00 ({pico[1]:.0f}%)")
        st.line_chart(df.set_index("hora")["pct"])
        st.bar_chart(ocupacion_por_hora(df))
        st.download_button("Descargar CSV", df.to_csv(index=False).encode("utf-8"), "historial.csv", "text/csv")
    ev = db.obtener_eventos(30)
    if ev:
        st.markdown("#### Eventos recientes")
        st.dataframe(pd.DataFrame(ev), use_container_width=True, hide_index=True)
    if cuenta["rol"] == "administrador" and st.button("Borrar historial y eventos"):
        db.limpiar_historial()
        st.rerun()


# ---------- usuarios ----------
def pagina_usuarios(estado, cuenta):
    st.subheader("Administración de usuarios")
    usuarios = db.listar_usuarios()
    st.dataframe(pd.DataFrame(usuarios), use_container_width=True, hide_index=True)
    with st.form("nuevo_usuario", clear_on_submit=True):
        st.markdown("**Crear cuenta**")
        a, b = st.columns(2)
        usuario = a.text_input("Usuario")
        nombre = b.text_input("Nombre completo")
        rol = a.selectbox("Rol", list(ROLES), format_func=ROLES.get)
        password = b.text_input("Contraseña", type="password")
        if st.form_submit_button("Crear", type="primary"):
            try:
                auth.crear_usuario(usuario, nombre, rol, password)
                st.success("Cuenta creada.")
            except ValueError as err:
                st.error(str(err))
    st.markdown("**Activar / desactivar o cambiar contraseña**")
    otros = [u["usuario"] for u in usuarios if u["usuario"] != cuenta["usuario"]]
    if otros:
        sel = st.selectbox("Usuario", otros, key="usr_sel")
        c1, c2 = st.columns(2)
        actual = next(u for u in usuarios if u["usuario"] == sel)
        if c1.button("Desactivar" if actual["activo"] else "Activar", use_container_width=True):
            db.actualizar_activo(sel, not actual["activo"])
            st.rerun()
        nueva = c2.text_input("Nueva contraseña", type="password", key="usr_pw")
        if c2.button("Cambiar contraseña", use_container_width=True):
            try:
                auth.cambiar_password(sel, nueva)
                st.success("Contraseña actualizada.")
            except ValueError as err:
                st.error(str(err))


# ---------- asistente ----------
def _escribir(texto):
    """Entrega la respuesta palabra por palabra, como si Gerardo Bot la fuera escribiendo."""
    for palabra in texto.split(" "):
        yield palabra + " "
        time.sleep(0.03)


def pagina_bot(estado, cuenta, voz_activa):
    st.subheader("Gerardo Bot · asistente virtual")
    mostrar_bot()
    st.caption("Gerardo Bot entiende preguntas escritas con tus propias palabras (aunque tengan errores), recuerda de qué zona hablabas "
               "y calcula tendencias con los datos en vivo del parqueo.")
    chat = st.session_state.setdefault("chat", [])
    for rol, texto in chat:
        st.chat_message("user" if rol == "user" else "assistant").write(texto)
    st.caption("Prueba preguntando:")
    for fila in (SUGERENCIAS[:4], SUGERENCIAS[4:]):
        for col, sug in zip(st.columns(len(fila)), fila):
            if col.button(sug, key=f"sug_{sug}", use_container_width=True):
                st.session_state["pregunta_rapida"] = sug
    pregunta = st.chat_input("Escriba su pregunta…") or st.session_state.pop("pregunta_rapida", None)
    if pregunta:
        st.chat_message("user").write(pregunta)
        with estado.lock:
            espacios = [dict(e) for e in estado.espacios]
            muestras = list(estado.muestras)
        pico = hora_pico(a_dataframe(db.obtener_historial(500)))
        with st.chat_message("assistant"):
            with st.status("Gerardo Bot está analizando…", expanded=False) as pasos:
                st.write("Leyendo los datos en vivo del parqueo")
                time.sleep(0.25)
                st.write("Interpretando tu pregunta")
                r = analizar(pregunta, espacios, chat, muestras, pico, db.obtener_excursiones(datetime.now().strftime("%Y-%m-%d")))
                time.sleep(0.25)
                st.write("Preparando la respuesta")
                pasos.update(label="Análisis listo", state="complete")
            st.write_stream(_escribir(r["texto"]))
            st.caption(f"Intención detectada: {INTENCIONES[r['intencion']]} · Datos en vivo de las {datetime.now().strftime('%H:%M:%S')}")
        chat += [("user", pregunta), ("bot", r["texto"])]
        if voz_activa:
            hablar(r["texto"])
    st.markdown('<div class="aviso-bot">Gerardo Bot es un sistema en prueba y puede cometer errores. Verifique los datos importantes en el panel.</div>',
                unsafe_allow_html=True)
    mostrar_voz()
