"""Genera el manual de usuario en PDF (portada con carnets, índice, introducción y manual con capturas).
Guarde sus capturas en capturas/manual_01.png ... manual_14.png (el orden y lo que debe mostrar cada una está en FIGURAS)
y ejecute desde la raíz del proyecto:
    python3 tools/generar_manual_pdf.py
El PDF se crea en docs/Manual_Usuario_ParkUGB_Monitor_2.0.pdf. Las capturas que falten salen como un recuadro vacío."""
import os
import sys

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Frame, Image, KeepTogether, PageBreak, PageTemplate, Paragraph,
                                Spacer, Table, TableStyle)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generar_informe import (AZUL, BUL, CEL, CELH, CLARO, DOCENTE, GRIS, H1, H2, INTEGRANTES, NAVY, P, PL, W, H,  # noqa: E402
                             Titulo, espaciado, tabla, vinetas)
from reportlab.platypus import Flowable

SALIDA = "docs/Manual_Usuario_ParkUGB_Monitor_2.0.pdf"
FECHA = "11/12/2026"
VERSION = "1.0"
PASO_INDICE = 15.5
PIE = ParagraphStyle("PIE", parent=P, fontSize=8.5, leading=11, textColor=GRIS, alignment=1)

# Capturas que debe tomar el equipo (carpeta capturas/, nombres manual_01.png ... manual_14.png)
FIGURAS = {
    1: "Pantalla de inicio de sesión con las cinco pestañas de acceso",
    2: "Panel en vivo: tarjetas de ocupación, aviso y mapa del campus",
    3: "Barra lateral: resumen en vivo, simulación, contacto y ayuda",
    4: "Mapa ampliado en una zona (por ejemplo la zona C)",
    5: "Tarjeta «Análisis de tendencias»",
    6: "Gerardo Bot respondiendo una pregunta, con el aviso de sistema en prueba",
    7: "Página Excursiones: formulario para registrar una excursión (sesión de docente)",
    8: "Calle de abordaje y buses ampliada, con una excursión registrada",
    9: "Página Vigilantes: registro de una entrada o salida (sesión de vigilante)",
    10: "Reservas: selección de una reserva y espacios reservados (en violeta) en la zona C",
    11: "Panel con espacios seleccionados y el menú de clic derecho abierto",
    12: "Zona D con espacios en mantenimiento marcados con cono y aviso «En construcción»",
    13: "Página Historial: gráficas, hora pico y eventos",
    14: "Página Usuarios (sesión de administrador)",
}
EXTENSIONES = (".png", ".PNG", ".jpg", ".jpeg", ".JPG")


class Indice(Flowable):
    """Índice con puntos guía; se parte en bloques para que pueda ocupar más de una página."""
    def __init__(self, entradas, paginas):
        super().__init__()
        self.entradas, self.paginas = entradas, paginas

    def wrap(self, aw, ah):
        self.aw = aw
        return aw, PASO_INDICE * len(self.entradas) + 4

    def split(self, aw, ah):
        n = int((ah - 4) // PASO_INDICE)
        if n >= len(self.entradas) or n < 3:
            return []
        return [Indice(self.entradas[:n], self.paginas), Indice(self.entradas[n:], self.paginas)]

    def draw(self):
        c, y = self.canv, PASO_INDICE * len(self.entradas) - 8
        for clave, texto, nivel in self.entradas:
            x = 0 if nivel == 1 else 1.0 * cm
            fuente, tam = ("Helvetica-Bold", 10) if nivel == 1 else ("Helvetica", 9)
            c.setFont(fuente, tam); c.setFillColor(NAVY)
            c.drawString(x, y, clave); c.drawString(x + 1.3 * cm, y, texto)
            ancho = c.stringWidth(texto, fuente, tam)
            pag = str(self.paginas.get(clave, "?"))
            c.setFont("Helvetica", 9); c.setFillColor(GRIS)
            inicio, fin = x + 1.3 * cm + ancho + 6, self.aw - c.stringWidth(pag, "Helvetica", 9) - 6
            c.drawString(inicio, y, "." * int(max(0, fin - inicio) / c.stringWidth(".", "Helvetica", 9)))
            c.setFillColor(NAVY); c.drawRightString(self.aw, y, pag)
            y -= PASO_INDICE


def politicas(filas):
    """Tabla de políticas: código, enunciado y cómo se cumple."""
    return tabla([["Código", "Política", "Cómo se cumple"]] + filas, [1.7 * cm, 10.3 * cm, 4.9 * cm])


def ruta_captura(n):
    for ext in EXTENSIONES:
        r = f"capturas/manual_{n:02d}{ext}"
        if os.path.exists(r):
            return r
    return None


def figura(n):
    texto = f"<b>Figura {n}.</b> {FIGURAS[n]}"
    ruta = ruta_captura(n)
    if ruta:
        w, h = PILImage.open(ruta).size
        esc = min(15.5 * cm / w, 10.5 * cm / h)
        return KeepTogether([Spacer(1, 4), Image(ruta, width=w * esc, height=h * esc), Spacer(1, 3), Paragraph(texto, PIE), Spacer(1, 8)])
    caja = Table([[Paragraph(f"[Insertar aquí la captura de pantalla]<br/>{FIGURAS[n]}", ParagraphStyle("x", parent=PIE, textColor=GRIS))]],
                 colWidths=[15.5 * cm], rowHeights=[3.8 * cm])
    caja.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), .8, GRIS), ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f6f7fb")),
                              ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    return KeepTogether([Spacer(1, 4), caja, Spacer(1, 3), Paragraph(texto, PIE), Spacer(1, 8)])


def pasos(items):
    return [Paragraph(t, BUL, bulletText=f"{i}.") for i, t in enumerate(items, 1)]


# ---------- portada y pie ----------
def portada(c, doc):
    c.setFillColor(AZUL)
    c.rect(0, H - 234, W, 234, stroke=0, fill=1)
    ancho = 292
    c.drawImage("assets/logo_ugb.png", 58, H - 48 - ancho * 315 / 769, width=ancho, height=ancho * 315 / 769, mask="auto")
    c.setFillColor(colors.white)
    espaciado(c, 58, H - 186, "FACULTAD DE CIENCIA Y TECNOLOGÍA", "Helvetica", 8, 3.2)
    # tarjeta blanca con el logo del sistema
    c.setFillColor(colors.white); c.roundRect(W - 52 - 188, H - 150, 188, 100, 10, stroke=0, fill=1)
    c.drawImage("assets/logo.png", W - 52 - 180, H - 150 + 20, width=172, height=57.3, mask="auto")
    c.setFillColor(NAVY); c.setFont("Helvetica-Bold", 28); c.drawString(58, H - 296, "MANUAL DE USUARIO")
    c.setFillColor(AZUL); c.setFont("Helvetica-Bold", 12)
    c.drawString(58, H - 322, f"ParkUGB Monitor 2.0  ·  Versión {VERSION}")

    def fila(y, etiqueta, valores):
        c.setFillColor(AZUL)
        espaciado(c, 58, y, etiqueta, "Helvetica-Bold", 7, 2.5)
        c.setFillColor(colors.HexColor("#1f2937"))
        for i, v in enumerate(valores):
            if isinstance(v, tuple):
                c.setFont("Helvetica", 10); c.drawString(186, y - 2 - 18 * i, v[0])
                c.setFillColor(AZUL); c.setFont("Helvetica-Bold", 7.5)
                c.drawString(186 + c.stringWidth(v[0], "Helvetica", 10) + 8, y - 2 - 18 * i, v[1]); c.setFillColor(colors.HexColor("#1f2937"))
            else:
                c.setFont("Helvetica", 10); c.drawString(186, y - 2 - 18 * i, v)
        c.setStrokeColor(colors.HexColor("#d5d9e8")); c.setLineWidth(.6)
        yl = y - 14 - 18 * (len(valores) - 1) - 4
        c.line(52, yl, W - 52, yl)
        return y - 36 - 18 * (len(valores) - 1)

    y = fila(H - 358, "INTEGRANTES", INTEGRANTES)
    y = fila(y, "DOCENTE", [DOCENTE])
    y = fila(y, "ASIGNATURA", ["Programación Computacional III"])
    y = fila(y, "TRABAJO", ["Parcial del tercer cómputo: manual de usuario, políticas y privacidad"])
    c.setFillColor(CLARO); c.rect(52, 84, W - 104, 48, stroke=0, fill=1)
    c.setFillColor(AZUL); c.rect(52, 130, W - 104, 2, stroke=0, fill=1)
    for x, et, val in ((64, "FECHA", FECHA), (250, "GRUPO", "A2SSPO1"), (420, "CICLO", "2 - 2026")):
        c.setFillColor(AZUL)
        espaciado(c, x, 118, et, "Helvetica-Bold", 6.5, 2.2)
        c.setFillColor(NAVY); c.setFont("Helvetica-Bold", 11); c.drawString(x, 99, val)


def pie(c, doc):
    # encabezado con el logo del sistema
    c.drawImage("assets/logo.png", 52, H - 50, width=72, height=24, mask="auto")
    c.setFont("Helvetica", 8); c.setFillColor(GRIS)
    c.drawRightString(W - 52, H - 40, f"Manual de usuario  ·  Versión {VERSION}")
    c.setStrokeColor(colors.HexColor("#d5d9e8")); c.setLineWidth(.5); c.line(52, H - 54, W - 52, H - 54)
    # pie de página
    c.line(52, 46, W - 52, 46)
    c.drawString(52, 34, "ParkUGB Monitor 2.0 · Universidad Gerardo Barrios · Uso académico")
    c.drawRightString(W - 52, 34, f"Página {doc.page}")


class Documento(BaseDocTemplate):
    def __init__(self, nombre):
        super().__init__(nombre, pagesize=letter, leftMargin=52, rightMargin=52, topMargin=70, bottomMargin=62,
                         title="ParkUGB Monitor 2.0 - Manual de usuario", author="Equipo ParkUGB Monitor")
        marco = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="f")
        self.addPageTemplates([PageTemplate(id="portada", frames=[marco], onPage=portada, autoNextPageTemplate="cuerpo"),
                               PageTemplate(id="cuerpo", frames=[marco], onPage=pie)])
        self.paginas_encontradas = {}

    def afterFlowable(self, f):
        if isinstance(f, Titulo):
            self.paginas_encontradas[f.clave] = self.page


def contenido():
    s = []
    A = s.append
    entradas = []

    def h1(clave, texto, espacio=6):
        A(CondPageBreak(espacio * cm))
        entradas.append((clave, texto, 1)); A(Titulo(f"{clave}. {texto}", H1, clave))

    def h2(clave, texto, espacio=5):
        A(CondPageBreak(espacio * cm))
        entradas.append((clave, texto, 2)); A(Titulo(f"{clave} {texto}", H2, clave))

    A(Spacer(1, 1)); A(PageBreak())

    # ---------- ficha del documento ----------
    A(Paragraph("Ficha del documento", H1))
    A(tabla([
        ["Campo", "Detalle"],
        ["Título", "Manual de usuario, políticas de uso y privacidad de ParkUGB Monitor 2.0"],
        ["Sistema", "ParkUGB Monitor 2.0: monitoreo del estacionamiento de la Universidad Gerardo Barrios"],
        ["Versión del documento", f"{VERSION} (primera edición)"],
        ["Fecha de elaboración", FECHA],
        ["Elaborado por", "Melvin Lizandro Castro Sorto, Luis Jeovanny Majano Rivera, Steven Moises Medrano Arbaiza y William Edgardo Vasquez Lopez"],
        ["Asignatura", "Programación Computacional III, grupo A2SSPO1, ciclo 2-2026"],
        ["Docente", DOCENTE],
        ["Estado", "Versión para evaluación académica. Las políticas están pendientes de aprobación por la Universidad Gerardo Barrios"],
        ["Clasificación", "Uso interno de la comunidad universitaria"],
    ], [4.2 * cm, 12.7 * cm]))
    A(Spacer(1, 10))
    A(Paragraph("Aviso", H2))
    A(Paragraph("ParkUGB Monitor 2.0 es un proyecto académico. Mientras no esté conectado a sensores reales, la ocupación que muestra es "
                "simulada y no debe usarse para tomar decisiones reales sobre el parqueo. Las políticas de este manual las propone el equipo del "
                "proyecto y entrarán en vigor como norma institucional solo cuando la universidad las apruebe.", P))
    A(Spacer(1, 6))
    A(Paragraph("Historial de cambios", H2))
    A(tabla([["Versión", "Fecha", "Descripción"],
             [VERSION, FECHA, "Primera edición: manual de usuario, políticas de uso, privacidad y seguridad."]], [2.2 * cm, 3 * cm, 11.7 * cm]))
    A(PageBreak())

    A(Paragraph("Índice", H1))
    indice_pos = len(s)
    A(PageBreak())

    # ---------------- 1 ----------------
    h1("1", "Introducción")
    h2("1.1", "Propósito", 4)
    A(Paragraph("En la Universidad Gerardo Barrios (UGB) quienes llegan en vehículo no saben si hay espacio en los parqueos, así que recorren una "
                "zona tras otra buscando un lugar. Además, los taxis y los vehículos de aplicación se detienen en la calle varios minutos para dejar "
                "a un estudiante y generan tráfico, y los buses de las excursiones no tienen dónde estacionarse.", P))
    A(Paragraph("<b>ParkUGB Monitor 2.0</b> resuelve estos problemas con una aplicación web hecha en Python con Streamlit y SQLite. Muestra en "
                "tiempo real un mapa del campus con 410 espacios en seis zonas, avisa por voz cuando el parqueo se llena, permite hacer reservas "
                "simples, registrar excursiones, marcar espacios en mantenimiento y consultar a Gerardo Bot, un asistente virtual basado en reglas "
                "y estadística. La calle exterior queda libre para una bahía de abordaje y para los buses de las excursiones.", P))
    A(Paragraph("Este manual explica, con capturas de pantalla y pasos, cómo usar cada función del sistema, y establece las políticas de uso, "
                "de privacidad y de seguridad que lo acompañan.", P))
    h2("1.2", "Alcance", 3)
    A(Paragraph("El manual cubre el uso diario del sistema por parte de todos sus roles, la instalación básica, las políticas aplicables y la "
                "solución de problemas comunes. No describe el código fuente, que está en la documentación técnica del proyecto.", P))
    h2("1.3", "A quién va dirigido", 4)
    A(KeepTogether(vinetas([
        "<b>Estudiantes:</b> consultan el mapa y preguntan a Gerardo Bot.",
        "<b>Docentes:</b> además registran sus excursiones.",
        "<b>Vigilantes:</b> registran entradas y salidas y reservan espacios.",
        "<b>Personal de monitoreo:</b> consultan el historial y administran el mantenimiento.",
        "<b>Administradores:</b> gestionan las cuentas y tienen acceso a todo."])))
    h2("1.4", "Convenciones del manual", 4)
    A(KeepTogether(vinetas([
        "Los nombres de botones y páginas aparecen en <b>negrita</b>.",
        "Los comandos y archivos aparecen en <font face='Courier'>letra de máquina</font>.",
        "Cada función indica <b>Quién</b> puede usarla y los pasos para hacerlo.",
        "Las políticas llevan un código (por ejemplo PU-01) para poder citarlas."])))

    # ---------------- 2 ----------------
    h1("2", "Descripción del sistema")
    h2("2.1", "Zonas del parqueo", 6)
    A(Paragraph("El campus tiene 410 espacios repartidos en seis zonas. Las zonas de carros incluyen espacios fijos para personas con discapacidad "
                "y para embarazadas.", P))
    A(tabla([
        ["Zona", "Nombre", "Vehículo", "Espacios"],
        ["A", "Auditorio", "Carros", "40"], ["B", "Edificio Hugo Lindo", "Carros", "50"],
        ["C", "Edificio Gerardo Barrios", "Carros", "150"], ["D", "Motocicletas", "Motos", "30"],
        ["E", "Edificio de enfermería", "Carros", "100"], ["F", "Zona de espera (cancha)", "Espera", "40"],
    ], [2 * cm, 7.4 * cm, 3.7 * cm, 3.8 * cm]))
    h2("2.2", "Colores del mapa", 4)
    A(tabla([
        ["Color", "Significado"],
        ["Verde", "Espacio libre"], ["Rojo", "Espacio ocupado"], ["Amarillo", "Zona de espera"],
        ["Celeste y rosado", "Espacio para discapacidad y espacio para embarazadas"],
    ], [4 * cm, 12.9 * cm]))
    h2("2.3", "Funciones principales", 5)
    A(KeepTogether(vinetas([
        "Mapa del campus con actualización automática cada 2 segundos y alerta de voz cuando un parqueo se llena.",
        "Reservas simples: nombre, día y parqueo asignado por el sistema.",
        "Registro de excursiones y parqueo de buses; bahía de abordaje para Uber y taxis.",
        "Menú de clic derecho sobre los espacios, con opciones distintas para cada rol.",
        "Historial, gráficas, hora pico y descarga en CSV.",
        "Gerardo Bot: asistente que responde preguntas y pronostica la ocupación."])))
    h2("2.4", "Datos simulados", 3)
    A(Paragraph("La ocupación la genera un simulador con tres escenarios (Flujo normal, Hora pico y Salida). La conexión con los sensores reales "
                "de la maqueta (ESP32 con sensores ultrasónicos) es una etapa futura del proyecto.", P))

    # ---------------- 3 ----------------
    h1("3", "Primeros pasos")
    h2("3.1", "Cómo ejecutar el sistema", 5)
    A(Paragraph("Con Python 3 instalado, abra una terminal en la carpeta del proyecto y ejecute:", PL))
    A(KeepTogether(pasos([
        "Crear el entorno virtual: <font face='Courier'>python3 -m venv venv</font>",
        "Activarlo: <font face='Courier'>source venv/bin/activate</font> (en Windows: <font face='Courier'>venv\\Scripts\\activate</font>)",
        "Instalar las librerías: <font face='Courier'>pip install -r requirements.txt</font>",
        "Iniciar la aplicación: <font face='Courier'>streamlit run app.py</font>"])))
    A(Paragraph("Se abre sola en el navegador, normalmente en <font face='Courier'>http://localhost:8501</font>. La base de datos "
                "<font face='Courier'>datos/parkugb.db</font> se crea sola la primera vez. Para detener la aplicación, presione Ctrl + C en la terminal.", P))
    h2("3.2", "Roles y permisos", 6)
    A(Paragraph("Cada rol ve solo las páginas que necesita. Las cuentas de demostración (estudiante, docente, vigilante, monitor y admin) se "
                "crean automáticamente; sus contraseñas las entrega el equipo del proyecto.", P))
    A(tabla([
        ["Página", "Estudiante", "Docente", "Vigilante", "Monitoreo", "Admin."],
        ["Panel y Gerardo Bot", "Sí", "Sí", "Sí", "Sí", "Sí"],
        ["Excursiones", "No", "Registra", "Consulta", "Consulta", "Registra"],
        ["Vigilantes", "No", "No", "Sí", "No", "Sí"],
        ["Reservas", "No", "No", "Crea", "Consulta", "Crea"],
        ["Mantenimiento", "No", "No", "No", "Sí", "Sí"],
        ["Historial", "No", "No", "No", "Sí", "Sí"],
        ["Usuarios", "No", "No", "No", "No", "Sí"],
        ["Clic derecho en el mapa", "No", "No", "Libre, Reserva", "Libre, Mantenimiento", "Las tres"],
    ], [4.2 * cm, 2.2 * cm, 2.2 * cm, 2.8 * cm, 3.2 * cm, 2.3 * cm]))

    # ---------------- 4 ----------------
    A(PageBreak())
    h1("4", "Manual de usuario", 3)
    A(Paragraph("Cada apartado indica quién puede usar la función, los pasos para hacerlo y una captura de pantalla.", P))

    h2("4.1", "Inicio de sesión", 7)
    A(Paragraph("<b>Quién:</b> todos.", PL))
    A(KeepTogether(pasos([
        "Abra la dirección de la aplicación en el navegador.",
        "Elija la pestaña de su tipo de acceso: Estudiante, Docente, Vigilante, Monitoreo o Administrador.",
        "Escriba su usuario y su contraseña y presione <b>Ingresar</b>.",
        "Para salir, use <b>Cerrar sesión</b> al final de la barra lateral."])))
    A(Paragraph("Si elige una pestaña que no corresponde a su cuenta, o si la cuenta está desactivada, el sistema no lo deja entrar y se lo indica.", P))
    A(figura(1))

    h2("4.2", "Panel en vivo", 7)
    A(Paragraph("<b>Quién:</b> todos. Es la pantalla principal y se actualiza sola cada 2 segundos.", PL))
    A(KeepTogether(vinetas([
        "<b>Tarjetas:</b> autos libres y ocupados, motos, espacios accesibles, embarazadas y visitas.",
        "<b>Aviso:</b> verde cuando hay espacio y rojo cuando el parqueo está lleno.",
        "<b>Zonas:</b> el porcentaje de ocupación de cada una, de la A a la F.",
        "<b>Mapa:</b> cada espacio cambia de color: verde libre, rojo ocupado, celeste discapacidad y rosado embarazadas."])))
    A(Paragraph("Presione <b>Probar voz</b> una vez al entrar: el navegador exige una interacción antes de permitir el audio. Cuando el parqueo de autos o "
                "el de motos se llena, el sistema lo anuncia por voz y recomienda la zona de espera.", P))
    A(figura(2))

    h2("4.3", "Barra lateral", 7)
    A(Paragraph("<b>Quién:</b> todos. Está a la izquierda en todas las páginas.", PL))
    A(KeepTogether(vinetas([
        "<b>Menú:</b> las páginas de su rol.",
        "<b>Resumen en vivo:</b> semáforo de disponibilidad, autos y motos libres y la mejor zona.",
        "<b>Voz y simulación:</b> activar las alertas y elegir el escenario (Flujo normal, Hora pico o Salida).",
        "<b>Contacto de la UGB:</b> Facebook, teléfono 2645 6500, sitio web y cómo llegar.",
        "<b>Cómo usar ParkUGB</b> y <b>Acerca del proyecto</b>.",
        "<b>Reiniciar espacios:</b> solo para el administrador."])))
    A(figura(3))

    h2("4.4", "Ampliar una zona", 7)
    A(Paragraph("<b>Quién:</b> todos.", PL))
    A(KeepTogether(pasos([
        "En el panel, busque el selector de zona sobre el mapa.",
        "Elija la letra de la zona que le interesa; el mapa se acerca a ella.",
        "Elija <b>Calle</b> para ver la bahía de abordaje y los buses. Quite la selección para volver al mapa completo."])))
    A(figura(4))

    h2("4.5", "Análisis de tendencias", 7)
    A(Paragraph("<b>Quién:</b> todos. Aparece en el panel y se calcula con las últimas lecturas de ocupación.", PL))
    A(KeepTogether(vinetas([
        "Indica la <b>zona recomendada</b> ahora, con un índice de 0 a 100.",
        "Dice si cada zona se está llenando, liberando o está estable.",
        "Estima en cuántos minutos se llenaría cada zona."])))
    A(figura(5))

    h2("4.6", "Gerardo Bot", 9)
    A(Paragraph("<b>Quién:</b> todos. Es un asistente basado en reglas y estadística, no usa inteligencia artificial.", PL))
    A(KeepTogether(pasos([
        "Abra la página <b>Gerardo Bot</b>.",
        "Escriba su pregunta con sus palabras, aunque tenga errores, o toque una sugerencia.",
        "Lea la respuesta; también se reproduce por voz."])))
    A(KeepTogether(tabla([
        ["Ejemplo", "Qué responde"],
        ["espacios libres", "Cuántos espacios hay"],
        ["zona B", "El estado de esa zona"],
        ["compara A y C", "Una comparación entre zonas"],
        ["¿cuál zona se llena primero?", "El pronóstico por zona"],
        ["dónde estaciono", "La zona recomendada"],
        ["¿hay excursiones hoy?", "Excursiones y buses del día"],
    ], [6 * cm, 10.9 * cm])))
    A(Paragraph("Recuerda de qué zona habló («¿y ahí cuántos hay?»). Al final de la conversación aparece el aviso: «Gerardo Bot es un sistema en "
                "prueba y puede cometer errores».", P))
    A(figura(6))

    h2("4.7", "Excursiones", 9)
    A(Paragraph("<b>Quién:</b> los docentes y el administrador registran; vigilantes y monitoreo consultan.", PL))
    A(KeepTogether(pasos([
        "Abra la página <b>Excursiones</b>.",
        "Escriba el destino y la asignatura.",
        "Elija la fecha y las horas de salida y de regreso.",
        "Indique cuántos buses (de 1 a 3) y cuántos estudiantes irán.",
        "Presione guardar. Si hay un error, el sistema lo muestra en rojo para corregirlo."])))
    A(Paragraph("El sistema calcula unos 45 estudiantes por bus y avisa si no caben los buses en la calle ese día. Una excursión registrada se "
                "puede cancelar.", P))
    A(figura(7))

    h2("4.8", "Calle de abordaje y buses", 8)
    A(Paragraph("<b>Quién:</b> todos la ven en el mapa. La calle exterior ya no se usa para motos: están dentro del campus, en la zona D.", PL))
    A(KeepTogether(vinetas([
        "<b>Bahía de abordaje:</b> para que taxis y vehículos de aplicación dejen o recojan a un estudiante, máximo 2 minutos.",
        "<b>Parqueo de buses:</b> caben 3 buses. Cada uno aparece en el mapa desde 30 minutos antes de la salida de la excursión.",
        "El panel muestra el aviso <b>Excursiones de hoy</b> con destino, hora y buses."])))
    A(figura(8))

    h2("4.9", "Vigilantes: entradas y salidas", 7)
    A(Paragraph("<b>Quién:</b> vigilante y administrador. Sirve cuando un sensor no detecta un vehículo.", PL))
    A(KeepTogether(pasos([
        "Abra la página <b>Vigilantes</b>.",
        "Elija la zona y la categoría del vehículo.",
        "Registre la entrada o la salida."])))
    A(figura(9))

    h2("4.10", "Reservas", 9)
    A(Paragraph("<b>Quién:</b> vigilante y administrador crean; el personal de monitoreo solo consulta.", PL))
    A(KeepTogether(pasos([
        "Abra la página <b>Reservas</b>.",
        "Escriba el <b>nombre</b> de la reserva, por ejemplo «Visita del Ministerio de Educación».",
        "Elija el <b>día</b> y la <b>zona</b>, e indique cuántos espacios.",
        "Presione reservar: el sistema asigna el parqueo, procurando que queden juntos, y lo muestra."])))
    A(Paragraph("Si el día es hoy, los espacios se marcan de inmediato en el mapa. Si es otro día, se activan solos ese día y se liberan al terminar. "
                "El registro se puede filtrar, cancelar y descargar en CSV.", P))
    A(figura(10))

    h2("4.11", "Menú de clic derecho sobre los espacios", 11)
    A(Paragraph("<b>Quién:</b> vigilante, monitoreo y administrador, cada uno con opciones distintas. Estudiantes y docentes no lo ven.", PL))
    A(KeepTogether(pasos([
        "En el panel, toque los cuadros de los espacios que quiere cambiar; puede seleccionar varios.",
        "Dé clic derecho sobre uno de los seleccionados.",
        "Elija la acción y, si lo pide, complete el cuadro (nombre y día de la reserva, o motivo del mantenimiento).",
        "Si su equipo no tiene clic derecho, use los botones sobre el mapa o mantenga presionado el espacio en una pantalla táctil."])))
    A(tabla([
        ["Acción", "Qué hace", "Quién la tiene"],
        ["Libre", "Quita la reserva o termina el mantenimiento", "Vigilante, monitoreo, administrador"],
        ["Mantenimiento", "Marca el espacio como no disponible, con motivo", "Monitoreo, administrador"],
        ["Reserva", "Reserva el espacio con nombre y día", "Vigilante, administrador"],
    ], [3 * cm, 8.4 * cm, 5.5 * cm]))
    A(figura(11))

    h2("4.12", "Mantenimiento", 7)
    A(Paragraph("<b>Quién:</b> monitoreo y administrador.", PL))
    A(KeepTogether(pasos([
        "Abra la página <b>Mantenimiento</b>.",
        "Elija la zona y el rango de espacios.",
        "Elija el motivo: Mantenimiento, Construcción, Limpieza u Otro, y confirme.",
        "Al terminar el trabajo, use la opción de terminar el mantenimiento para devolver los espacios al servicio."])))
    A(figura(12))

    h2("4.13", "Historial", 7)
    A(Paragraph("<b>Quién:</b> monitoreo y administrador. Muestra la ocupación por hora, la hora pico y la lista de eventos.", PL))
    A(KeepTogether(pasos([
        "Abra la página <b>Historial</b>.",
        "Revise las gráficas y los eventos registrados.",
        "Descargue los datos en CSV si los necesita."])))
    A(figura(13))

    h2("4.14", "Usuarios", 7)
    A(Paragraph("<b>Quién:</b> solo el administrador.", PL))
    A(KeepTogether(pasos([
        "Abra la página <b>Usuarios</b>.",
        "Cree una cuenta con usuario (3 a 20 caracteres), nombre, rol y contraseña de al menos 6 caracteres.",
        "Active o desactive cuentas y cambie contraseñas cuando haga falta."])))
    A(figura(14))

    # ---------------- 5 POLÍTICAS DE USO ----------------
    A(PageBreak())
    h1("5", "Políticas de uso", 3)
    h2("5.1", "Objeto y alcance", 3)
    A(Paragraph("Estas políticas regulan el uso de ParkUGB Monitor 2.0 y de los espacios que administra. Se aplican a todas las personas que "
                "tienen una cuenta, sea cual sea su rol, y a los vehículos que usan el parqueo, la calle de abordaje y el parqueo de buses.", P))
    A(Paragraph("Las políticas las propone el equipo del proyecto. Deben ser revisadas y aprobadas por la Universidad Gerardo Barrios antes de aplicarse "
                "como norma institucional. La columna «Cómo se cumple» indica si el sistema hace cumplir la regla o si depende de las personas.", P))
    h2("5.2", "Principios", 4)
    A(KeepTogether(vinetas([
        "<b>Uso responsable:</b> el sistema se usa solo para gestionar el parqueo.",
        "<b>Mínimo privilegio:</b> cada persona recibe solo los permisos que necesita para su trabajo.",
        "<b>Veracidad:</b> la información que se registra debe ser verdadera.",
        "<b>Respeto por los espacios prioritarios y por la seguridad vial</b> en el campus y en la calle."])))
    h2("5.3", "Cuentas y acceso", 6)
    A(politicas([
        ["PU-01", "Cada cuenta es personal e intransferible. No se comparten usuarios ni contraseñas.", "Responsabilidad del usuario"],
        ["PU-02", "Solo el administrador crea, activa y desactiva cuentas.", "El sistema lo exige: la página Usuarios es solo del administrador"],
        ["PU-03", "El usuario tiene de 3 a 20 caracteres: minúsculas, números, punto o guion bajo.", "El sistema lo exige"],
        ["PU-04", "La contraseña tiene al menos 6 caracteres. Se recomiendan 10 o más, con letras y números.", "El sistema exige el mínimo de 6"],
        ["PU-05", "Las cuentas que ya no se necesitan se desactivan.", "El administrador; el sistema bloquea el ingreso"],
        ["PU-06", "Se cierra la sesión al terminar, sobre todo en equipos compartidos.", "Responsabilidad del usuario"],
        ["PU-07", "Las cuentas de demostración se cambian o se desactivan antes del uso con personas reales.", "El administrador"],
    ]))
    h2("5.4", "Reservas", 6)
    A(politicas([
        ["PU-08", "Solo vigilantes y administradores crean reservas; los demás roles las consultan.", "El sistema lo exige"],
        ["PU-09", "La reserva lleva un nombre claro que permita saber para quién es, por ejemplo «Visita del Ministerio de Educación».", "El sistema pide al menos 3 letras"],
        ["PU-10", "El día de la reserva no puede ser anterior a hoy.", "El sistema lo exige"],
        ["PU-11", "Los espacios de discapacidad y de embarazadas no se reservan.", "El sistema solo asigna espacios generales y de motos"],
        ["PU-12", "Una reserva de otro día no bloquea los espacios hoy: se activa sola el día indicado.", "El sistema lo hace"],
        ["PU-13", "La reserva que ya no se va a usar se cancela para liberar los espacios.", "Responsabilidad de quien la creó"],
    ]))
    h2("5.5", "Excursiones", 6)
    A(politicas([
        ["PU-14", "Solo docentes y administradores registran excursiones.", "El sistema lo exige"],
        ["PU-15", "La excursión se registra con anticipación, de preferencia un día antes, para que vigilantes y monitoreo se enteren.", "Responsabilidad del docente"],
        ["PU-16", "Se indica destino, fecha, horas, de 1 a 3 buses y de 1 a 300 estudiantes. La hora de regreso es posterior a la de salida.", "El sistema lo exige"],
        ["PU-17", "El grupo debe caber en los buses: se calculan unos 45 estudiantes por bus.", "El sistema avisa si no cabe"],
        ["PU-18", "Si la excursión se cancela, el docente la cancela en el sistema.", "Responsabilidad del docente"],
    ]))
    h2("5.6", "Calle: abordaje, buses y motos", 6)
    A(politicas([
        ["PU-19", "La bahía de abordaje es solo para subir o bajar personas, con un máximo de 2 minutos. No es zona de estacionamiento.", "Vigilantes y conductores"],
        ["PU-20", "Si el estudiante necesita más tiempo, el conductor continúa y estaciona en otro lugar para no detener el tráfico.", "Conductores"],
        ["PU-21", "Los buses se estacionan en la calle solo cuando hay una excursión registrada, hasta 3 a la vez.", "El sistema limita los lugares; vigilantes verifican"],
        ["PU-22", "Las motocicletas se estacionan dentro del campus, en la zona D, y no en la calle.", "Vigilantes y motociclistas"],
    ]))
    h2("5.7", "Espacios prioritarios", 4)
    A(Paragraph("Los espacios para personas con discapacidad y para embarazadas son fijos y están en las zonas A, B, C y E.", P))
    A(politicas([
        ["PU-23", "Solo los usan las personas a quienes están destinados.", "Vigilantes y conductores"],
        ["PU-24", "Ningún rol puede reservarlos ni cambiar su tipo desde el sistema.", "El sistema lo exige"],
    ]))
    h2("5.8", "Mantenimiento", 5)
    A(politicas([
        ["PU-25", "Solo monitoreo y administradores marcan espacios en mantenimiento.", "El sistema lo exige"],
        ["PU-26", "Cada marca lleva un motivo: Mantenimiento, Construcción, Limpieza u Otro.", "El sistema lo exige"],
        ["PU-27", "Un espacio en mantenimiento no se reserva ni cuenta como libre.", "El sistema lo hace"],
        ["PU-28", "Al terminar el trabajo, el espacio vuelve al servicio.", "Monitoreo o administrador"],
    ]))
    h2("5.9", "Uso aceptable", 5)
    A(Paragraph("Está permitido usar el sistema para consultar la ocupación, hacer las gestiones que corresponden al rol de cada persona y "
                "pedir ayuda a Gerardo Bot. Está prohibido:", PL))
    A(KeepTogether(vinetas([
        "intentar entrar a páginas de otro rol, o con la cuenta de otra persona;",
        "registrar reservas, excursiones, mantenimientos o entradas y salidas falsos;",
        "alterar, borrar o copiar sin permiso los datos del sistema o el archivo de la base de datos;",
        "usar la información del sistema para fines distintos de la gestión del parqueo."])))
    h2("5.10", "Incumplimiento", 5)
    A(Paragraph("Quien incumpla estas políticas puede recibir, según la gravedad y a criterio de la universidad: una advertencia, la suspensión "
                "temporal de su cuenta, la desactivación definitiva de su cuenta o la remisión del caso a las autoridades universitarias. "
                "El administrador es quien aplica las medidas sobre las cuentas.", P))

    # ---------------- 6 PRIVACIDAD ----------------
    h1("6", "Política de privacidad y protección de datos personales", 6)
    h2("6.1", "Responsable y contacto", 4)
    A(Paragraph("Mientras el sistema sea un proyecto académico, el equipo de desarrollo responde por su funcionamiento. Cuando la universidad lo "
                "adopte, la UGB será quien decida para qué se usan los datos y el administrador del sistema será el contacto para cualquier "
                "consulta sobre ellos (sección 11).", P))
    h2("6.2", "Datos que se guardan", 7)
    A(tabla([
        ["Dato", "Quién lo genera", "Para qué se guarda"],
        ["Usuario, nombre y rol", "El administrador, al crear la cuenta", "Identificar a la persona y darle sus permisos"],
        ["Contraseña", "El usuario o el administrador", "Verificar el ingreso. No se guarda: solo una huella cifrada (PBKDF2 con sal)"],
        ["Reservas: nombre, día, espacio y usuario que la creó", "Vigilante o administrador", "Ordenar los parqueos"],
        ["Excursiones: destino, fecha, horas, buses, estudiantes, docente", "Docente o administrador", "Reservar lugar en la calle"],
        ["Mantenimientos: zona, rango, motivo y usuario", "Monitoreo o administrador", "Saber qué espacios no están disponibles"],
        ["Historial y eventos de ocupación", "El propio sistema", "Estadísticas, hora pico y pronósticos"],
    ], [5.6 * cm, 4.6 * cm, 6.7 * cm]))
    h2("6.3", "Datos que no se recopilan", 4)
    A(KeepTogether(vinetas([
        "Placas de los vehículos, ni documentos de identidad, ni teléfonos de los visitantes: la reserva simple solo pide un nombre y un día.",
        "Fotografías, grabaciones de audio o de video: las alertas de voz solo reproducen sonido y no graban.",
        "Ubicación del dispositivo y datos de pago.",
        "Las preguntas a Gerardo Bot: no se guardan en la base de datos y solo existen mientras dura la sesión."])))
    A(Paragraph("<b>Reservas de versiones anteriores:</b> las bases de datos creadas con la primera versión del sistema pueden contener documento, "
                "teléfono y placa de visitantes. El administrador debe protegerlas o eliminarlas.", P))
    h2("6.4", "Finalidad del uso de los datos", 4)
    A(Paragraph("Los datos se usan únicamente para administrar el parqueo del campus: controlar el acceso por rol, ordenar reservas, excursiones y "
                "mantenimientos, y mostrar la ocupación y sus estadísticas. No se usan para publicidad ni se venden o ceden a terceros.", P))
    h2("6.5", "Dónde se guardan y quién los ve", 7)
    A(Paragraph("Todo se guarda en un archivo local de la computadora donde corre el sistema (<font face='Courier'>datos/parkugb.db</font>). El sistema "
                "no envía datos a servicios externos y no necesita internet para funcionar.", P))
    A(tabla([
        ["Dato", "Quién puede verlo"],
        ["Lista de usuarios", "Solo el administrador"],
        ["Reservas", "Vigilante, monitoreo y administrador"],
        ["Excursiones", "Docente, vigilante, monitoreo y administrador"],
        ["Mantenimientos e historial", "Monitoreo y administrador"],
        ["Ocupación de los espacios", "Todos los usuarios"],
    ], [7.5 * cm, 9.4 * cm]))
    h2("6.6", "Conservación", 4)
    A(Paragraph("El sistema no borra los datos por sí solo. Se propone que el administrador conserve el historial durante un ciclo académico, "
                "elimine las reservas y excursiones ya vencidas al terminar cada ciclo y desactive las cuentas de quienes dejen de usar el sistema.", P))
    h2("6.7", "Derechos de las personas", 4)
    A(Paragraph("Toda persona con cuenta puede pedir al administrador que le muestre los datos que el sistema guarda sobre ella, que corrija un dato "
                "incorrecto o que desactive su cuenta cuando ya no la necesite. El administrador debe atender la solicitud y dejar constancia.", P))
    h2("6.8", "Cambios a esta política", 3)
    A(Paragraph("Cualquier cambio se publica en una nueva versión de este manual, con su fecha en el historial de cambios.", P))

    # ---------------- 7 SEGURIDAD ----------------
    h1("7", "Política de seguridad de la información", 6)
    h2("7.1", "Medidas del sistema", 5)
    A(KeepTogether(vinetas([
        "<b>Control de acceso por rol:</b> cada página y cada acción comprueban el rol de quien la usa.",
        "<b>Contraseñas protegidas:</b> se guardan con PBKDF2 y una sal distinta para cada cuenta.",
        "<b>Cuentas desactivables:</b> el administrador puede bloquear el ingreso de una cuenta sin borrar su historial.",
        "<b>Registro de eventos:</b> las reservas, los mantenimientos y los cambios de estado quedan en el historial de eventos."])))
    h2("7.2", "Responsabilidades", 6)
    A(tabla([
        ["Quién", "Responsabilidad"],
        ["Usuario", "Proteger su contraseña, cerrar la sesión y avisar si sospecha que alguien usó su cuenta"],
        ["Administrador", "Crear y desactivar cuentas, cambiar las contraseñas de demostración, proteger el archivo de la base de datos y hacer copias de respaldo"],
        ["Equipo del proyecto", "Corregir fallas de seguridad que se reporten y mantener este manual al día"],
    ], [3.6 * cm, 13.3 * cm]))
    h2("7.3", "Copias de respaldo", 3)
    A(Paragraph("Se propone que el administrador copie el archivo <font face='Courier'>datos/parkugb.db</font> al terminar cada semana y antes de actualizar el sistema, "
                "y que guarde las copias en un lugar al que solo él tenga acceso.", P))
    h2("7.4", "Qué hacer ante un incidente", 5)
    A(KeepTogether(pasos([
        "Si sospecha que alguien usó su cuenta, cambie su contraseña o pida al administrador que lo haga.",
        "Informe al administrador qué ocurrió, cuándo y en qué página.",
        "El administrador desactiva la cuenta afectada, revisa el historial de eventos y deja constancia del caso.",
        "Si hubo pérdida o alteración de datos, el administrador restaura la última copia de respaldo."])))
    h2("7.5", "Buenas prácticas para los usuarios", 4)
    A(KeepTogether(vinetas([
        "Use una contraseña larga que no use en otros sitios.",
        "No deje la sesión abierta en computadoras de uso común.",
        "Desconfíe de quien le pida su usuario o su contraseña: el equipo del proyecto y el administrador nunca se las piden."])))

    # ---------------- 8 LIMITACIONES ----------------
    h1("8", "Limitaciones y aviso legal", 8)
    A(KeepTogether(vinetas([
        "<b>Proyecto académico:</b> ParkUGB Monitor 2.0 fue desarrollado por estudiantes de la UGB para la materia Programación Computacional III.",
        "<b>Datos simulados:</b> mientras no se conecten los sensores, la ocupación es simulada y no debe usarse para decisiones reales.",
        "<b>Gerardo Bot:</b> es un sistema en prueba y puede cometer errores. No usa inteligencia artificial: responde con reglas y estadística.",
        "<b>Sin garantía:</b> el sistema se ofrece tal como está. No sustituye la señalización del campus ni las indicaciones de los vigilantes.",
        "<b>Marcas:</b> el nombre y el logotipo de la Universidad Gerardo Barrios pertenecen a la universidad y se usan aquí solo para identificar el proyecto."])))

    # ---------------- 9 PROBLEMAS ----------------
    h1("9", "Solución de problemas")
    A(tabla([
        ["Problema", "Solución"],
        ["No puedo ingresar", "Elija la pestaña de su rol y revise la contraseña. Si sigue igual, pida al administrador que revise su cuenta."],
        ["No se escucha la voz", "Presione «Probar voz» una vez y revise el volumen del equipo."],
        ["El mapa no cambia", "Recargue la página con Cmd + Shift + R (Ctrl + Shift + R en Windows)."],
        ["No aparece el clic derecho", "Los estudiantes y docentes no lo tienen. En otros roles, use los botones sobre el mapa o mantenga presionado el espacio."],
        ["No puedo reservar un espacio", "Elija un espacio general: los de discapacidad, embarazadas y mantenimiento no se reservan."],
        ["La excursión no se guarda", "Lea el mensaje en rojo: fecha pasada, regreso antes de la salida, más de 3 buses o grupo que no cabe."],
        ["streamlit: command not found", "Active el entorno virtual con source venv/bin/activate, o use python3 -m streamlit run app.py."],
    ], [5 * cm, 11.9 * cm]))

    # ---------------- 10 GLOSARIO ----------------
    h1("10", "Glosario", 6)
    A(tabla([
        ["Término", "Significado"],
        ["Panel", "Pantalla principal con el mapa y las tarjetas de ocupación"],
        ["Zona", "Parqueo identificado con una letra, de la A a la F"],
        ["Espacio prioritario", "Espacio fijo para personas con discapacidad o embarazadas"],
        ["Zona de espera", "Zona F, con 40 espacios, a la que se dirige a los conductores cuando los parqueos están llenos"],
        ["Bahía de abordaje", "Lugar de la calle para subir o bajar personas, máximo 2 minutos"],
        ["Escenario", "Modo del simulador: Flujo normal, Hora pico o Salida"],
        ["Hora pico", "Hora en que la ocupación es más alta"],
        ["Simulador", "Programa que genera la ocupación mientras no hay sensores reales"],
        ["Gerardo Bot", "Asistente virtual del sistema, basado en reglas y estadística"],
        ["CSV", "Archivo de tabla que se abre en Excel o en Hojas de cálculo"],
        ["ESP32", "Microcontrolador de la maqueta que, a futuro, enviará la lectura de los sensores"],
        ["PBKDF2", "Método para guardar contraseñas de forma cifrada, de modo que no se puedan leer"],
    ], [4.2 * cm, 12.7 * cm]))

    # ---------------- 11 CONTACTO ----------------
    h1("11", "Contacto y soporte", 5)
    A(tabla([
        ["Medio", "Dato"],
        ["Facebook de la UGB", "facebook.com/ugboficial"],
        ["Teléfono de la UGB", "2645 6500"],
        ["Sitio web de la UGB", "ugb.edu.sv"],
        ["Docente de la materia", DOCENTE],
        ["Equipo del proyecto", "Grupo A2SSPO1, Programación Computacional III"],
    ], [5 * cm, 11.9 * cm]))
    A(Spacer(1, 6))
    A(Paragraph("Para reportar un problema, indique qué estaba haciendo, en qué página y qué mensaje apareció, y envíelo al administrador del sistema "
                "o al equipo del proyecto.", P))
    return s, entradas, indice_pos


def construir():
    paginas = {}
    for _ in range(2):          # primera pasada: ubica los títulos; segunda: escribe el índice con sus páginas
        doc = Documento(SALIDA)
        hist, entradas, pos = contenido()
        hist.insert(pos, Indice(entradas, paginas))
        doc.build(hist)
        paginas = dict(doc.paginas_encontradas)
    faltan = [n for n in FIGURAS if not ruta_captura(n)]
    print("Manual generado:", SALIDA)
    if faltan:
        print("Capturas que faltan (capturas/manual_NN.png):", ", ".join(f"{n:02d}" for n in faltan))


if __name__ == "__main__":
    construir()
