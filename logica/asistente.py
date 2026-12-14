"""Gerardo Bot: asistente virtual basado en reglas (sin IA externa).

Entiende preguntas escritas de forma libre: tolera errores de ortografía, recuerda la zona de la que se habló, pronostica
cuándo se llena una zona (logica/analisis.py) y siempre responde con los datos en vivo del parqueo.
"""
import difflib
import random
import re
import unicodedata

from datos.config import LUGARES_BUSES, MINUTOS_ABORDAJE, SALUDO_BOT, ZONA_ESPERA, ZONA_MOTOS, ZONAS
from datos.mapa import NOMBRES_CORTOS
from logica import analisis
from logica import excursiones as exc
from logica.mantenimiento import alertas as alertas_mantenimiento
from logica.ocupacion import resumen_general, resumen_zona, zonas_llenas

ABRE = ("¡Claro! ", "¡Con gusto! ", "¡Buena pregunta! ", "¡Vamos a ver! ", "¡Enseguida! ")
CIERRA = (" ¡Que tengas un excelente día en la UGB!", " ¡Mucho éxito en tus clases!", " ¡Estoy para ayudarte!", " ¡Vamos UGB!", "")
TIPS = ("Llega unos 15 minutos antes de tu clase: en la hora pico los parqueos se llenan rápido.",
        "Si el parqueo de autos está lleno, la zona de espera (la cancha) siempre es tu mejor plan.",
        "Los espacios para personas con discapacidad y mujeres embarazadas son solo para quien los necesita. ¡Gracias por respetarlos!",
        "Antes de salir de casa, revisa el panel de ParkUGB: así sabes dónde hay espacio.",
        "Compartir el viaje con un compañero libera espacios para todos. ¡Entre más, mejor!")


def _alegre(texto):
    """Abre y cierra la respuesta con un toque cálido y universitario."""
    return random.choice(ABRE) + texto + random.choice(CIERRA)


NOMBRES_TIPO = {"discapacidad": "para personas con discapacidad", "embarazada": "para mujeres embarazadas"}


def normalizar(texto):
    sin_tilde = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in sin_tilde if unicodedata.category(c) != "Mn").strip()


def _coincide(t, claves, cutoff=0.82):
    """True si el texto contiene alguna clave; las palabras sueltas también se comparan sin exigir ortografía exacta."""
    palabras = [w.strip("¿?¡!.,;:") for w in t.split()]
    for c in claves:
        if c in t:
            return True
        if " " not in c and len(c) >= 5 and difflib.get_close_matches(c, palabras, n=1, cutoff=cutoff):
            return True
    return False


ALIAS_ZONAS = {z: (normalizar(n),) for z, n in NOMBRES_CORTOS.items()}


def _zonas_mencionadas(t, letras_sueltas=False):
    """Zonas nombradas en el texto, en orden: «zona B», «la B», «y la B», «Hugo Lindo», «auditorio»…
    Con `letras_sueltas` también acepta «A y C» (útil al comparar, donde no hay confusión con la palabra «a»)."""
    hallazgos = []
    palabras = [w.strip("¿?¡!.,;:") for w in t.split()]
    for z, cfg in ZONAS.items():
        letra = z.lower()
        nombres = {normalizar(cfg["nombre"].split("(")[0]), *ALIAS_ZONAS.get(z, ())}
        pos = [m.start() for m in re.finditer(rf"\b(?:zona|la|el|en|de|y)\s+{letra}\b", t)]
        if t.strip(" ?!.¿¡") == letra:
            pos.append(0)
        pos += [t.find(n) for n in nombres if len(n) > 4 and n in t]
        if letras_sueltas and letra in palabras:
            pos.append(palabras.index(letra))
        if not pos:                                         # nombre con errores de ortografía: «audtorio», «enfermeria»
            pos += [i for n in nombres if " " not in n and len(n) >= 7
                    for i, w in enumerate(palabras) if difflib.SequenceMatcher(None, n, w).ratio() >= 0.8]
        if pos:
            hallazgos.append((min(pos), z))
    return [z for _, z in sorted(hallazgos)]


def _zona_mencionada(t):
    zonas = _zonas_mencionadas(t)
    return zonas[0] if zonas else None


def _zona_de_contexto(historial):
    """Última zona de la que se habló en la conversación (la del usuario tiene prioridad sobre la del bot)."""
    for rol, texto in reversed(list(historial)):
        z = _zona_mencionada(normalizar(texto))
        if z and rol == "user":
            return z
    for rol, texto in reversed(list(historial)):
        z = _zona_mencionada(normalizar(texto))
        if z:
            return z
    return None


def _texto_zona(espacios, z):
    cfg, r = ZONAS[z], resumen_zona(espacios, z)
    if r["espera"]:
        return f"La zona de espera ({cfg['nombre']}) tiene {r['libres']} lugares libres de {r['total']}."
    txt = f"Zona {z} ({cfg['nombre']}): {r['libres']} libres de {r['total']}, {r['pct']}% ocupada."
    if r["llena"]:
        txt += " Está LLENA."
    if r["mantenimiento"]:
        txt += f" {r['mantenimiento']} espacios están en mantenimiento."
    esp = [f"{l} {NOMBRES_TIPO[t]}" for t, (l, _) in r["especiales"].items()]
    return txt + (" Espacios especiales libres: " + ", ".join(esp) + "." if esp else "")


SUGERENCIAS = ("¿Cuántos espacios libres hay?", "¿Dónde estaciono?", "¿Cuál zona se llena primero?", "Dame un resumen",
               "¿Cómo está la zona B?", "Compara A y C", "¿Hay espacio para motos?", "¿Hay excursiones hoy?")
INTENCIONES = {"saludo": "Saludo", "gracias": "Agradecimiento", "despedida": "Despedida", "estado": "Estado del bot", "tip": "Consejo",
               "moto": "Motocicletas", "excursion": "Excursiones y buses", "abordaje": "Abordaje (Uber y taxi)", "accesible": "Espacios accesibles", "embarazada": "Espacios para embarazadas",
               "mantenimiento": "Mantenimiento", "reservas": "Reservas de visitas", "espera": "Zona de espera",
               "zona": "Consulta de zona", "comparar": "Comparación de zonas", "prediccion": "Pronóstico de ocupación",
               "resumen": "Resumen general", "pico": "Hora pico", "llena": "Zonas llenas", "recomendar": "Recomendación de zona",
               "libres": "Espacios libres", "desconocida": "Sin coincidencia", "vacia": "Pregunta vacía"}


def _porcentaje_zona(espacios, z):
    r = resumen_zona(espacios, z)
    return f"zona {z}: {r['libres']} libres de {r['total']} ({r['pct']}% ocupada)"


def _palabras(t, claves):
    """True si alguna clave aparece como palabra completa (evita que «bus» se active con «busco»)."""
    return bool(set(w.strip("¿?¡!.,;:") for w in t.split()) & set(claves))


def _texto_excursiones(excursiones, ahora):
    hoy = ahora.strftime("%Y-%m-%d")
    de_hoy = exc.de_hoy(excursiones, hoy)
    if de_hoy:
        partes = [f"{e['destino']} (salida {e['hora_salida']}, {e['buses']} bus{'es' if e['buses'] != 1 else ''} en la calle desde las {_restar(e['hora_salida'])})"
                  for e in de_hoy]
        return f"Hoy hay {len(de_hoy)} excursión(es): " + "; ".join(partes) + ". Los buses se estacionan en la calle de abordaje y buses."
    proximas = exc.proximas(excursiones, hoy)
    if proximas:
        e = proximas[0]
        return (f"Hoy no hay excursiones. La próxima es a {e['destino']} el {e['fecha']} a las {e['hora_salida']} "
                f"({e['buses']} bus{'es' if e['buses'] != 1 else ''}, {e['estudiantes']} estudiantes).")
    return "No hay excursiones programadas. Los docentes pueden registrarlas en la pestaña Excursiones."


def _restar(hora):
    from datos.config import ANTICIPACION_BUS
    m = exc._hora(hora).hour * 60 + exc._hora(hora).minute - ANTICIPACION_BUS
    return f"{max(m, 0) // 60:02d}:{max(m, 0) % 60:02d}"


def analizar(pregunta, espacios, historial=(), muestras=(), pico=None, excursiones=(), ahora=None):
    """Interpreta la pregunta y responde. Devuelve {'texto', 'intencion', 'zona'}; la intención se muestra en pantalla."""
    t = normalizar(pregunta or "")
    g = resumen_general(espacios)
    historial, muestras = list(historial), list(muestras)

    def res(texto, intencion, zona=None):
        return {"texto": texto, "intencion": intencion, "zona": zona}

    if not t:
        return res("¡Cuéntame! Escribe tu pregunta, por ejemplo: «¿cuántos espacios libres hay?».", "vacia")
    zonas = _zonas_mencionadas(t)
    contexto = _zona_de_contexto(historial)
    previa = normalizar(next((x for r, x in reversed(historial) if r == "user"), ""))
    if _coincide(t, ("gracias", "muy amable")):
        return res(random.choice(("¡Con mucho gusto! Para eso estoy.", "¡De nada! ¡Que te vaya excelente hoy!", "¡Un placer ayudarte!")), "gracias")
    if _coincide(t, ("adios", "chao", "hasta luego", "nos vemos")):
        return res(random.choice(("¡Hasta pronto! ¡Que tengas un gran día en la UGB!", "¡Nos vemos! ¡Mucho éxito en tus clases!")), "despedida")
    if _coincide(t, ("como estas", "como te va", "que tal")):
        return res("¡Superbién, con toda la energía de la UGB! ¿En qué te ayudo con los parqueos?", "estado")
    if _coincide(t, ("consejo", "tip", "recomendacion para")):
        return res("¡Un tip de Gerardo Bot! " + random.choice(TIPS), "tip")
    if _coincide(t, ("hola", "buenas", "quien eres", "ayuda", "que puedes")):
        return res(SALUDO_BOT, "saludo")
    if _coincide(t, ("hora pico", "hora mas llena", "mas gente", "horario pico")):
        if pico:
            return res(_alegre(f"Según el historial guardado, la hora pico suele ser a las {pico[0]:02d}:00, con cerca de {pico[1]:.0f}% de ocupación."), "pico")
        return res("Todavía no tengo suficiente historial para saber la hora pico. Deja correr el sistema unos minutos y vuelve a preguntarme.", "pico")
    if _coincide(t, ("prediccion", "pronostico", "tendencia", "se llena", "se llene", "se va a llenar", "llenara", "cuanto falta",
                     "cuando se llen", "proyeccion", "va a haber espacio")) or (zonas and t.startswith("y ") and _coincide(previa, ("se llena", "llenara", "cuanto falta", "pronostico", "tendencia"))):
        z = zonas[0] if zonas else contexto
        if z in ZONAS and ZONAS[z]["vehiculo"] == "carro":
            return res(_alegre(analisis.frase_pronostico(z, analisis.pronostico(muestras, z, resumen_zona(espacios, z)["libres"]),
                                                          resumen_zona(espacios, z)["libres"])), "prediccion", z)
        pron = analisis.pronosticos(espacios, muestras)
        cerca = sorted((p["minutos_lleno"], zz) for zz, p in pron.items() if p["minutos_lleno"])
        if cerca:
            zz = cerca[0][1]
            return res(_alegre(analisis.frase_pronostico(zz, pron[zz], resumen_zona(espacios, zz)["libres"])), "prediccion", zz)
        if all(p["tendencia"] == "sin datos" for p in pron.values()):
            return res("Estoy recopilando datos para calcular tendencias; pregúntame de nuevo en un minuto.", "prediccion")
        return res(_alegre("Por ahora ninguna zona de autos está por llenarse pronto. " + analisis.observaciones(espacios, muestras)[0]), "prediccion")
    if _coincide(t, ("resumen", "reporte", "como esta todo", "panorama", "estado general", "informe")):
        partes = [f"Autos: {g['libres']} libres de {g['total']} ({g['pct']}% ocupado). Motos: {g['moto_libres']} libres de {g['moto_total']}. "
                  f"Zona de espera: {g['espera_libres']} libres."]
        al = alertas_mantenimiento(espacios)
        if al:
            partes.append("Hay espacios en mantenimiento: " + "; ".join(al) + ".")
        return res(_alegre(" ".join(partes + analisis.observaciones(espacios, muestras, pico))), "resumen")
    if _coincide(t, ("compar", "versus", " vs ", "diferencia entre")) and len(_zonas_mencionadas(t, True)) >= 2:
        a, b = _zonas_mencionadas(t, True)[:2]
        ra, rb = resumen_zona(espacios, a), resumen_zona(espacios, b)
        mejor = a if ra["libres"] >= rb["libres"] else b
        return res(_alegre(f"{_porcentaje_zona(espacios, a)[0].upper() + _porcentaje_zona(espacios, a)[1:]}; {_porcentaje_zona(espacios, b)}. "
                           f"Ahora mismo la zona {mejor} tiene más espacio libre."), "comparar", mejor)
    if _coincide(t, ("excursion", "excursiones")) or _palabras(t, ("bus", "buses", "autobus", "autobuses", "gira", "giras")):
        from datetime import datetime
        return res(_alegre(_texto_excursiones(list(excursiones), ahora or datetime.now())), "excursion")
    if _coincide(t, ("uber", "taxi", "abordaje", "dejar a", "dejan", "recoger", "bajar a", "bajarse", "dejarlo", "dejarla")):
        return res(_alegre(f"Para dejar o recoger a un estudiante use la bahía de abordaje de la calle principal, fuera del parqueo: máximo "
                           f"{MINUTOS_ABORDAJE} minutos y sin estacionarse, para no generar tráfico. Los buses de excursiones usan los "
                           f"{LUGARES_BUSES} lugares de esa misma calle. Las motos ya no se parquean allí: usan la zona D dentro del campus."), "abordaje")
    if _coincide(t, ("moto", "motocicleta")):
        txt = f"Zona {ZONA_MOTOS} de motocicletas: {g['moto_libres']} libres de {g['moto_total']}."
        return res(_alegre(txt + (" Está LLENA, ¡paciencia, motero!" if g["moto_lleno"] else " ¡Hay lugar para tu moto!")), "moto", ZONA_MOTOS)
    if _coincide(t, ("discapacidad", "discapacitado", "accesible", "silla de ruedas")):
        return res(_alegre(f"Hay {g['discapacidad_libres']} espacios libres para personas con discapacidad en las zonas de autos."), "accesible")
    if "embaraz" in t:
        return res(_alegre(f"Hay {g['embarazada_libres']} espacios libres para mujeres embarazadas."), "embarazada")
    if _coincide(t, ("mantenimiento", "construccion", "obra", "cerrado", "bloqueado")):
        al = alertas_mantenimiento(espacios)
        return res("¡Ojo! Hay espacios fuera de servicio: " + "; ".join(al) + "." if al
                   else "¡Buenas noticias! No hay espacios en mantenimiento ni construcción.", "mantenimiento")
    if _coincide(t, ("visita", "reserva", "visitante")):
        return res(_alegre(f"Hay {g['reservados']} espacios reservados para visitas. Las reservas las registra un vigilante "
                           "(solo para visitas) tocando el espacio en el mapa de la pestaña Reservas."), "reservas")
    if _coincide(t, ("espera", "cancha")) and not zonas:
        return res(_alegre(f"La zona de espera ({ZONAS[ZONA_ESPERA]['nombre']}) tiene {g['espera_libres']} lugares libres."), "espera", ZONA_ESPERA)
    if zonas:
        return res(_alegre(_texto_zona(espacios, zonas[0])), "zona", zonas[0])
    if contexto and _coincide(t, ("ahi", "alli", "esa zona", "esa", "ella", "alla")):
        return res(_alegre(_texto_zona(espacios, contexto)), "zona", contexto)
    if _coincide(t, ("lleno", "llena", "alerta")):
        if g["lleno"]:
            return res("¡Atención! Sí, el parqueo de autos está LLENO. Dirige a los conductores a la zona de espera.", "llena")
        llenas = sorted(zonas_llenas(espacios))
        return res("Zonas llenas: " + ", ".join(llenas) + "." if llenas else "¡Todo tranquilo! No hay zonas llenas por ahora.", "llena")
    if _coincide(t, ("mejor", "recomienda", "donde", "estacionar", "parquear", "estaciono", "parqueo")):
        rec = analisis.recomendar(espacios, muestras)
        if not rec:
            return res("Uy, no hay espacios generales libres. ¡Ve a la zona de espera!", "recomendar", ZONA_ESPERA)
        return res(_alegre(f"Te recomiendo la zona {rec['zona']} ({ZONAS[rec['zona']]['nombre']}): {rec['motivo']}. "
                           f"Su índice de recomendación es {rec['indice']} de 100."), "recomendar", rec["zona"])
    if _coincide(t, ("cuanto", "libre", "disponible", "ocupa", "porcentaje", "espacio")):
        return res(_alegre(f"Autos: {g['libres']} libres de {g['total']} ({g['pct']}% ocupado). "
                           f"Motos: {g['moto_libres']} libres de {g['moto_total']}."), "libres")
    cerca = difflib.get_close_matches(t, [normalizar(x) for x in SUGERENCIAS], n=1, cutoff=0.45)
    sug = SUGERENCIAS[[normalizar(x) for x in SUGERENCIAS].index(cerca[0])] if cerca else None
    return res((f"¡Ups, no estoy seguro de haber entendido! ¿Quisiste decir «{sug}»?" if sug else
                "¡Ups, no entendí! Prueba con: «espacios libres», «zona B», «compara A y C», «cuál zona se llena primero», "
                "«dame un resumen», «dónde estaciono» o «dame un tip».") , "desconocida")


def responder(pregunta, espacios, historial=(), muestras=(), pico=None):
    """Solo el texto de la respuesta (ver `analizar` para obtener también la intención detectada)."""
    return analizar(pregunta, espacios, historial, muestras, pico)["texto"]
