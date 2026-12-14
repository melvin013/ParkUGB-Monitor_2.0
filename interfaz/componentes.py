"""Componentes HTML del panel (funciones puras que devuelven texto HTML)."""
import base64
from html import escape

from datos import mapa
from interfaz.iconos import icono
from datos.config import AMARILLO, ANTICIPACION_BUS, AYUDA_PAGINAS, CONTACTOS_UGB, PERMISOS, PROYECTO, RAIZ, ROJO, ROLES, VERDE, ZONA_MOTOS, ZONAS
from logica import analisis
from logica import excursiones as exc
from logica.mantenimiento import alertas, rangos, texto_rango
from logica.ocupacion import color_por_pct, resumen_general, resumen_zona


def html_logo(tamano=58):
    """Logo animado hecho con CSS (se ve en cualquier navegador, sin imágenes)."""
    return (f'<i class="plogo" style="--s:{tamano}px" role="img" aria-label="Logo ParkUGB Monitor"><b class="P">P</b>'
            '<i class="w w1"></i><i class="w w2"></i><i class="dot"></i><em class="m"><b></b><b></b><b></b></em></i>')


def html_hero():
    return (f'<div class="hero">{html_logo(120)}<h1>Park<span>UGB</span> Monitor 2.0</h1>'
            '<p>Universidad Gerardo Barrios · Monitoreo inteligente de parqueos</p></div>')


def html_topbar(hora, nombre="", rol=""):
    quien = f'<span class="rol">{escape(ROLES.get(rol, rol))}</span> {escape(nombre)}' if nombre else ""
    return (f'<div class="topbar"><div class="brand">{html_logo(56)}<div>'
            '<h1>ParkUGB Monitor 2.0</h1><span>Universidad Gerardo Barrios · Monitoreo de parqueos</span></div></div>'
            f'<div class="live"><b>●</b>EN VIVO · {hora}<br><small>{quien}</small></div></div>')


def html_bot_animado(pequeno=False):
    """Página HTML (para components.html) con Gerardo Bot flotando, aura pulsante y burbuja de saludo."""
    ruta = RAIZ / "assets" / ("gerardobot_avatar.png" if pequeno else "gerardobot_solo.png")
    try:
        img = "data:image/png;base64," + base64.b64encode(ruta.read_bytes()).decode()
    except OSError:
        img = ""
    ancho = 70 if pequeno else 130
    burbuja = "" if pequeno else ('<div class="b">¡Hola! Soy <b>Gerardo Bot</b>, el asistente virtual de la UGB.'
                                  '<div class="p"><i></i><i></i><i></i></div></div>')
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
:root {{ color-scheme: light dark; --t:#14213d; --c:#ffffff; --l:#d6dce8; }}
@media (prefers-color-scheme: dark) {{ :root {{ --t:#e8eefc; --c:#131c2e; --l:#25324b; }} }}
body {{ margin:0; background:transparent; font-family:system-ui,sans-serif; color:var(--t); display:flex; align-items:center; gap:16px; padding:10px 6px; }}
.bot {{ position:relative; width:{ancho}px; flex:none; animation:flota 3s ease-in-out infinite; }}
.bot img {{ width:100%; display:block; filter:drop-shadow(0 10px 12px rgba(31,47,209,.35)); animation:guino 5s infinite; transform-origin:50% 30%; }}
.aura {{ position:absolute; inset:-6px; border-radius:50%; border:2px solid #5ef2b8; opacity:0; animation:aura 2.4s ease-out infinite; }}
.aura.a2 {{ animation-delay:1.2s; }}
.on {{ position:absolute; right:2px; top:2px; width:14px; height:14px; border-radius:50%; background:#3cd68f; border:3px solid var(--c); animation:latido 1.4s infinite; }}
.b {{ background:var(--c); border:1px solid var(--l); border-radius:16px; padding:12px 16px; font-size:14px; line-height:1.4; position:relative; box-shadow:0 6px 18px rgba(20,33,61,.12); }}
.b:before {{ content:""; position:absolute; left:-8px; top:26px; width:14px; height:14px; background:var(--c); border-left:1px solid var(--l); border-bottom:1px solid var(--l); transform:rotate(45deg); }}
.p {{ margin-top:6px; }} .p i {{ display:inline-block; width:7px; height:7px; margin-right:4px; border-radius:50%; background:#4f46e5; animation:punto 1.2s infinite; }}
.p i:nth-child(2) {{ animation-delay:.2s; }} .p i:nth-child(3) {{ animation-delay:.4s; }}
@keyframes flota {{ 50% {{ transform:translateY(-9px); }} }}
@keyframes aura {{ 0% {{ transform:scale(.85); opacity:.8; }} 100% {{ transform:scale(1.3); opacity:0; }} }}
@keyframes latido {{ 50% {{ transform:scale(1.3); }} }}
@keyframes punto {{ 0%,80%,100% {{ transform:translateY(0); opacity:.4; }} 40% {{ transform:translateY(-5px); opacity:1; }} }}
@keyframes guino {{ 0%,92%,100% {{ transform:rotate(0); }} 94% {{ transform:rotate(-4deg); }} 97% {{ transform:rotate(4deg); }} }}
</style></head><body><div class="bot"><i class="aura"></i><i class="aura a2"></i><img src="{img}" alt="Gerardo Bot"><i class="on"></i></div>{burbuja}</body></html>"""


def html_kpis(espacios):
    g = resumen_general(espacios)
    color = color_por_pct(g["pct"])
    tarjetas = [
        (VERDE, "Autos libres", g["libres"], f"de {g['total']} espacios habilitados", ""),
        (ROJO, "Autos ocupados", g["ocupados"], f"{g['pct']}% de ocupación", ""),
        (AMARILLO, "Motos libres", g["moto_libres"], f"de {g['moto_total']} en zona {ZONA_MOTOS}", ""),
        ("#06b6d4", "Accesibles libres", g["discapacidad_libres"], "discapacidad", ""),
        ("#ec4899", "Embarazadas libres", g["embarazada_libres"], "espacios preferenciales", ""),
        ("#8b5cf6", "Reservados", g["reservados"], "visitas con reserva", ""),
        ("#f59e0b", "En mantenimiento", g["mantenimiento"], "espacios fuera de servicio", ""),
        (color, "Ocupación", f"{g['pct']}%", "", f'<div class="bar"><div style="width:{g["pct"]}%;background:{color}"></div></div>'),
    ]
    return '<div class="kpis">' + "".join(
        f'<div class="kpi" style="--c:{c}"><small>{t}</small><b>{v}</b><em>{d}</em>{b}</div>' for c, t, v, d, b in tarjetas
    ) + "</div>"


def html_banner(espacios):
    g = resumen_general(espacios)
    out = ""
    mant = alertas(espacios)
    if mant:
        ic = icono("cono", 22)
        out += '<div class="banner mant">' + "<br>".join(ic + " " + escape(a) for a in mant) + "</div>"
    if g["lleno"]:
        destino = (f"dirigir los vehículos a la zona de espera ({g['espera_libres']} lugares libres)"
                   if g["espera_libres"] else "pedir a los conductores esperar en la calle de acceso")
        out += f'<div class="banner full">{icono("alerta", 24)} PARQUEO LLENO · Avisar a los vigilantes de la entrada y {destino}.</div>'
    else:
        mejores = ", ".join(f"Zona {z} ({n})" for z, n in sorted(g["libres_por_zona"].items(), key=lambda x: -x[1]) if n)
        out += f'<div class="banner ok">{icono("ok", 22)} Hay espacios disponibles para autos · Dirigir a: {mejores}</div>'
    if g["moto_lleno"]:
        out += f'<div class="banner moto">{icono("moto", 24)} PARQUEO DE MOTOCICLETAS LLENO (zona {ZONA_MOTOS}) · Avisar a los vigilantes.</div>'
    return out


def html_slot(e):
    t, ocupado, num = e["tipo"], e["ocupado"], e["id"][1:]
    if e.get("mantenimiento"):
        clase, ico, titulo = "s-mant", icono("cono", 22), f'{mapa.codigo(e["id"])} · en {e["mantenimiento"].lower()}'
    elif ocupado:
        clase, ico, titulo = "s-ocupado", icono("moto" if t == "moto" else "auto", 24), f'{mapa.codigo(e["id"])} · ocupado'
    elif e.get("reserva"):
        clase, ico, titulo = "s-visita", icono("reserva", 22), f'{mapa.codigo(e["id"])} · reservado para visita'
    else:
        clase, ico = {"normal": ("s-libre", icono("libre", 22)), "moto": ("s-libre", icono("moto", 24)),
                      "discapacidad": ("s-accesible", icono("accesible", 22)), "embarazada": ("s-embarazada", icono("embarazada", 22)),
                      "espera": ("s-espera", icono("libre", 22))}[t]
        titulo = f'{mapa.codigo(e["id"])} · libre'
    return f'<div class="slot {clase}" data-id="{e["id"]}" title="{titulo}"><span>{ico}</span>{num}</div>'


def html_zona(espacios, zona):
    cfg, r = ZONAS[zona], resumen_zona(espacios, zona)
    color = color_por_pct(r["pct"])
    texto = "EN MANTENIMIENTO" if r["cerrada"] else "LLENA" if r["llena"] else f"{r['libres']} libres"
    if r["cerrada"]:
        color = AMARILLO
    titulo = "Zona de espera" if r["espera"] else f"Zona {zona}"
    chips = "".join(f'<span class="chip">{n} {libres}/{total}</span>' for n, (libres, total) in
                    ((_nombre_corto(t), v) for t, v in r["especiales"].items()))
    if r["reservados"]:
        chips += f'<span class="chip">Reservados {r["reservados"]}</span>'
    if r["mantenimiento"]:
        chips += f'<span class="chip">{icono("cono", 14)} Mantenimiento {r["mantenimiento"]}</span>'
    avisos = "".join(
        f'<div class="zmant">{icono("cono", 18)} EN {m.upper()}: {texto_rango(d, h)}</div>' for m, d, h in rangos(espacios, zona))
    slots = "".join(html_slot(e) for e in espacios if e["zona"] == zona)
    return (f'<div class="zona"><div class="zhead"><strong>{titulo} · {escape(cfg["nombre"])}</strong>'
            f'<span class="badge" style="background:{color}">{texto}</span></div>'
            f'<div class="bar"><div style="width:{r["pct"]}%;background:{color}"></div></div>'
            f'<div class="chips">{chips}</div>{avisos}<div class="slots">{slots}</div></div>')


def _nombre_corto(t):
    return {"discapacidad": icono("accesible", 14) + " Accesibles", "embarazada": icono("embarazada", 14) + " Embarazadas"}[t]


def html_leyenda():
    items = [("var(--verde)", "Libre"), ("var(--rojo)", "Ocupado"), ("#06b6d4", "Discapacidad"), ("#ec4899", "Embarazada"),
             ("var(--morado)", "Reservado (visita)"), ("var(--amarillo)", "Mantenimiento / zona de espera")]
    return '<div class="leyenda">' + "".join(f'<span><i style="border-color:{c}"></i>{n}</span>' for c, n in items) + "</div>"



def _datauri(nombre, mime):
    ruta = RAIZ / "assets" / nombre
    return f"data:{mime};base64," + base64.b64encode(ruta.read_bytes()).decode() if ruta.exists() else ""


def css_login():
    """Estilo solo de la pantalla de inicio de sesión: foto del campus con capa azul y texto claro (como el portal de la UGB)."""
    foto = _datauri("fondo_login.jpg", "image/jpeg")
    fondo = (f"linear-gradient(rgba(7,26,69,.78),rgba(7,26,69,.9)), url({foto}) center/cover no-repeat fixed" if foto
             else "linear-gradient(160deg,#071a45,#1f2fd1)")
    return f"""<style>
.stApp {{background:{fondo} !important}}
.hero h1, .hero p, .block-container h5, .block-container label p, [data-testid="stCaptionContainer"] p {{color:#ffffff !important}}
.hero h1 span {{color:#8fd3ff !important}}
.stTabs [data-baseweb="tab"] p {{color:#dbe6ff !important}}
.stTabs [aria-selected="true"] p {{color:#ffffff !important}}
[data-testid="stForm"] {{background:rgba(255,255,255,.1); border:1px solid rgba(255,255,255,.28); border-radius:16px}}
.stTextInput input {{background:#ffffff !important; color:#14213d !important}}
.stTextInput button svg {{color:#14213d !important; fill:#14213d !important}}
.login-ugb {{display:block; margin:0 auto 6px; width:230px; max-width:60%}}
</style>"""


def html_logo_ugb():
    logo = _datauri("logo_ugb.png", "image/png")
    return f'<img class="login-ugb" src="{logo}" alt="Universidad Gerardo Barrios">' if logo else ""




TENDENCIAS = {"llenándose": ("baja", "▼ Se llena"), "liberándose": ("sube", "▲ Se libera"),
              "estable": ("igual", "● Estable"), "sin datos": ("nada", "… Calculando")}


def html_analisis(espacios, muestras, pico=None):
    """Tarjeta «Análisis de tendencias»: zona recomendada, pronóstico por zona y observaciones (ver logica/analisis.py)."""
    muestras = list(muestras)
    pron = analisis.pronosticos(espacios, muestras)
    rec = analisis.recomendar(espacios, muestras)
    filas = ""
    for z, p in pron.items():
        r = resumen_zona(espacios, z)
        clase, texto = TENDENCIAS[p["tendencia"]]
        eta = f"llena en ~{p['minutos_lleno']} min" if p["minutos_lleno"] else (f"{p['ritmo']:+.0f}/min" if p["tendencia"] in ("llenándose", "liberándose") else "")
        marca = " mejor" if rec and rec["zona"] == z else ""
        filas += (f'<div class="an-fila{marca}"><b>{z}</b><span class="an-nom">{escape(mapa.NOMBRES_CORTOS[z])}</span>'
                  f'<div class="bar"><div style="width:{r["pct"]}%;background:{color_por_pct(r["pct"])}"></div></div>'
                  f'<span class="an-lib">{r["libres"]} {"libre" if r["libres"] == 1 else "libres"}</span><span class="an-t {clase}">{texto}</span><em>{eta}</em></div>')
    if rec:
        destacado = (f'<div class="an-rec"><small>Zona recomendada ahora</small><b>{rec["zona"]} · {escape(mapa.NOMBRES_CORTOS[rec["zona"]])}</b>'
                     f'<span>{escape(rec["motivo"])}</span><div class="an-ind"><i style="width:{rec["indice"]}%"></i></div>'
                     f'<em>Índice de recomendación: {rec["indice"]}/100</em></div>')
    else:
        destacado = '<div class="an-rec"><small>Zona recomendada ahora</small><b>Zona de espera</b><span>Los parqueos de autos están llenos.</span></div>'
    notas = "".join(f"<li>{escape(o)}</li>" for o in analisis.observaciones(espacios, muestras, pico)[1:])
    n = len(muestras)
    pie = (f"Tendencia calculada con las últimas {n} lecturas (regresión lineal sobre los espacios libres de cada zona)." if n >= analisis.MIN_MUESTRAS
           else "Recopilando lecturas para calcular tendencias…")
    return (f'<div class="analisis"><div class="mapa-head"><strong>Análisis de tendencias</strong><span>pronóstico por zona</span></div>'
            f'<div class="an-grid">{destacado}<div class="an-filas">{filas}</div></div>'
            + (f'<ul class="an-notas">{notas}</ul>' if notas else "") + f'<div class="mapa-credito">{pie}</div></div>')


def html_contacto():
    """Bloque «Universidad Gerardo Barrios» del menú lateral con sus enlaces (se abren en otra pestaña)."""
    filas = ""
    for ico, titulo, texto, enlace in CONTACTOS_UGB:
        externo = "" if enlace.startswith("tel:") else ' target="_blank" rel="noopener noreferrer"'
        filas += (f'<a class="side-link" href="{escape(enlace)}"{externo}>{icono(ico, 28, "ic")}'
                  f'<span><small>{escape(titulo)}</small><b>{escape(texto)}</b></span></a>')
    return f'<div class="side-links"><div class="side-tit">Contacto UGB</div>{filas}</div>'


def html_resumen_lateral(espacios, muestras):
    """Resumen siempre visible en el menú lateral: semáforo, libres y zona recomendada."""
    g = resumen_general(espacios)
    estado, color = (("Lleno", "rojo") if g["lleno"] else ("Casi lleno", "amarillo") if g["pct"] >= 90 else ("Hay espacio", "verde"))
    rec = analisis.recomendar(espacios, list(muestras))
    destino = (f'Mejor ahora: <b>zona {rec["zona"]}</b> ({escape(mapa.NOMBRES_CORTOS[rec["zona"]])})' if rec
               else "Mejor ahora: <b>zona de espera</b>")
    return (f'<div class="side-resumen"><div class="side-sem {color}"><i></i><b>{estado}</b><span>{g["pct"]}% ocupado</span></div>'
            f'<div class="side-nums"><div>{icono("auto", 22)}<b>{g["libres"]}</b><small>autos libres</small></div>'
            f'<div>{icono("moto", 22)}<b>{g["moto_libres"]}</b><small>motos libres</small></div></div>'
            f'<div class="side-mejor">{destino}</div></div>')


def html_acerca():
    equipo = "".join(f"<li>{escape(n)}</li>" for n in PROYECTO["equipo"])
    return (f'<div class="side-acerca"><b>{escape(PROYECTO["nombre"])}</b><br>Monitoreo inteligente de parqueos de la Universidad Gerardo Barrios.'
            f'<p><small>Materia</small><br>{escape(PROYECTO["materia"])}<br><small>Grupo</small><br>{escape(PROYECTO["grupo"])}'
            f'<br><small>Docente</small><br>{escape(PROYECTO["docente"])}</p><p><small>Equipo</small></p><ul>{equipo}</ul></div>')


NOMBRES_PAGINAS = {"bot": "Gerardo Bot"}


def html_ayuda(rol):
    items = "".join(f"<li><b>{escape(NOMBRES_PAGINAS.get(t, t.capitalize()))}:</b> {escape(AYUDA_PAGINAS[t])}</li>" for t in PERMISOS[rol])
    return (f'<div class="side-acerca"><p>Con su cuenta de <b>{escape(ROLES.get(rol, rol))}</b> puede usar:</p><ul>{items}</ul>'
            '<p>El mapa se actualiza solo cada 2 segundos. Active «Alerta de voz» y presione «Probar voz» para oír los avisos.</p></div>')


def html_excursiones_hoy(excursiones, ahora):
    """Aviso del panel: excursiones de hoy (buses en la calle) o la próxima; siempre recuerda la bahía de abordaje."""
    from datos.config import MINUTOS_ABORDAJE
    hoy = ahora.strftime("%Y-%m-%d")
    de_hoy = exc.de_hoy(list(excursiones), hoy)
    if de_hoy:
        filas = "".join(f"<li><b>{escape(e['destino'])}</b> · salida {e['hora_salida']}, regreso {e['hora_regreso']} · "
                        f"{e['buses']} bus{'es' if e['buses'] != 1 else ''} · {e['estudiantes']} estudiantes · {escape(e['docente'])}</li>" for e in de_hoy)
        cuerpo = f'<b>Excursiones de hoy</b> (los buses se estacionan en la calle desde {ANTICIPACION_BUS} min antes de la salida)<ul>{filas}</ul>'
        clase = "mant"
    else:
        prox = exc.proximas(list(excursiones), hoy)
        extra = (f" La próxima: <b>{escape(prox[0]['destino'])}</b>, {prox[0]['fecha']} a las {prox[0]['hora_salida']}." if prox else "")
        cuerpo = f"<b>Hoy no hay excursiones.</b>{extra} La calle de buses está libre."
        clase = "ok"
    return (f'<div class="banner {clase} banner-exc">{icono("bus", 26)} <div>{cuerpo}'
            f'<div class="banner-sub">Bahía de abordaje (Uber y taxi): máximo {MINUTOS_ABORDAJE} minutos para subir o bajar a un estudiante.</div></div></div>')


def html_zonas_interactivas(espacios):
    """Todas las zonas juntas (dentro del componente con clic derecho): las de autos y motos en dos columnas, la de espera a lo ancho."""
    from datos.config import ZONA_ESPERA
    zonas = "".join(html_zona(espacios, z).replace('class="zona"', 'class="zona ancho"' if z == ZONA_ESPERA else 'class="zona"', 1) for z in ZONAS)
    return f'<div class="grid-zonas">{zonas}</div>'
