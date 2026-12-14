"""Genera el informe PDF de la Entrega 2 (mismo formato del primer avance).
Coloque sus capturas en capturas/01.png ... 14.png y ejecute desde la raíz del proyecto:
    python3 tools/generar_informe.py
El informe se crea en docs/."""
import os

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas as lienzo
from reportlab.platypus import (BaseDocTemplate, Flowable, Frame, Image, KeepTogether, PageBreak, PageTemplate, Paragraph,
                                Spacer, Table, TableStyle, CondPageBreak)

SALIDA = "docs/Informe_Entrega2_ParkUGB_Monitor_2.0.pdf"
AZUL = colors.HexColor("#1c21d1")
NAVY = colors.HexColor("#0f1240")
CLARO = colors.HexColor("#eef0fb")
GRIS = colors.HexColor("#6b7280")
W, H = letter

# ---------- datos de la portada ----------
INTEGRANTES = [("Melvin Lizandro Castro Sorto", "SMSS018725"), ("Luis Jeovanny Majano Rivera", "SMSS025725"),
               ("Steven Moises Medrano Arbaiza", "SMSS025425"), ("William Edgardo Vasquez Lopez", "SMSS020525")]
DOCENTE = "Ing. Willian Alexis Montes Girón"
PRUEBAS = 85

# ---------- estilos ----------
P = ParagraphStyle("P", fontName="Helvetica", fontSize=10, leading=14.5, alignment=4, textColor=colors.HexColor("#1f2937"), spaceAfter=5)
PL = ParagraphStyle("PL", parent=P, alignment=0)
H1 = ParagraphStyle("H1", fontName="Helvetica-Bold", fontSize=16, leading=20, textColor=AZUL, spaceBefore=10, spaceAfter=6, keepWithNext=1)
H2 = ParagraphStyle("H2", fontName="Helvetica-Bold", fontSize=11.5, leading=15, textColor=NAVY, spaceBefore=6, spaceAfter=3, keepWithNext=1)
CEL = ParagraphStyle("CEL", fontName="Helvetica", fontSize=8.3, leading=10.8, textColor=colors.HexColor("#1f2937"))
CELH = ParagraphStyle("CELH", parent=CEL, fontName="Helvetica-Bold", textColor=colors.white)
BUL = ParagraphStyle("BUL", parent=P, leftIndent=14, bulletIndent=3, spaceAfter=2.5, alignment=0)


class Titulo(Paragraph):
    """Encabezado que recuerda en qué página cae, para armar el índice."""
    def __init__(self, texto, estilo, clave):
        super().__init__(texto, estilo)
        self.clave = clave


class Indice(Flowable):
    def __init__(self, entradas, paginas):
        super().__init__()
        self.entradas, self.paginas = entradas, paginas

    def wrap(self, aw, ah):
        self.aw = aw
        return aw, 20 * len(self.entradas) + 6

    def draw(self):
        c, y = self.canv, 20 * len(self.entradas)
        for clave, texto, nivel in self.entradas:
            x = 0 if nivel == 1 else 1.0 * cm
            c.setFont("Helvetica-Bold" if nivel == 1 else "Helvetica", 10.5 if nivel == 1 else 9.5)
            c.setFillColor(NAVY)
            c.drawString(x, y, f"{clave}")
            c.drawString(x + 1.3 * cm, y, texto)
            ancho = c.stringWidth(texto, "Helvetica-Bold" if nivel == 1 else "Helvetica", 10.5 if nivel == 1 else 9.5)
            pag = str(self.paginas.get(clave, "?"))
            c.setFont("Helvetica", 9.5)
            c.setFillColor(GRIS)
            inicio, fin = x + 1.3 * cm + ancho + 6, self.aw - c.stringWidth(pag, "Helvetica", 9.5) - 6
            c.drawString(inicio, y, "." * int(max(0, (fin - inicio)) / c.stringWidth(".", "Helvetica", 9.5)))
            c.setFillColor(NAVY)
            c.drawRightString(self.aw, y, pag)
            y -= 20


def tabla(filas, anchos, encabezado=True):
    datos = [[Paragraph(str(c), CELH if (i == 0 and encabezado) else CEL) for c in fila] for i, fila in enumerate(filas)]
    t = Table(datos, colWidths=anchos, repeatRows=1 if encabezado else 0)
    est = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("GRID", (0, 0), (-1, -1), .4, colors.HexColor("#d5d9e8")),
           ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
           ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6)]
    if encabezado:
        est += [("BACKGROUND", (0, 0), (-1, 0), AZUL)] + [("BACKGROUND", (0, i), (-1, i), CLARO) for i in range(2, len(filas), 2)]
    t.setStyle(TableStyle(est))
    return t


def vinetas(items):
    return [Paragraph(i, BUL, bulletText="•") for i in items]


# ---------- portada y pie ----------
def espaciado(c, x, y, texto, fuente, tam, sep):
    """Texto con letras separadas; restablece el espaciado para no afectar al texto siguiente."""
    t = c.beginText(x, y); t.setFont(fuente, tam); t.setCharSpace(sep); t.textOut(texto); t.setCharSpace(0); c.drawText(t)



def portada(c, doc):
    c.setFillColor(AZUL)
    c.rect(0, H - 234, W, 234, stroke=0, fill=1)
    ancho = 292
    c.drawImage("assets/logo_ugb.png", 58, H - 48 - ancho * 315 / 769, width=ancho, height=ancho * 315 / 769, mask="auto")
    c.setFillColor(colors.white)
    espaciado(c, 58, H - 186, "FACULTAD DE CIENCIA Y TECNOLOGÍA", "Helvetica", 8, 3.2)
    c.setFillColor(NAVY); c.setFont("Helvetica-Bold", 26); c.drawString(58, H - 296, "SEGUNDO AVANCE")
    c.setFillColor(AZUL); c.setFont("Helvetica-Bold", 10); c.drawString(58, H - 320, "ParkUGB Monitor 2.0  ·  Programación Computacional III")

    def fila(y, etiqueta, valores, linea=True):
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
        if linea:
            c.setStrokeColor(colors.HexColor("#d5d9e8")); c.setLineWidth(.6)
            yl = y - 14 - 18 * (len(valores) - 1) - 4
            c.line(52, yl, W - 52, yl)
        return y - 36 - 18 * (len(valores) - 1)

    y = fila(H - 356, "INTEGRANTES", INTEGRANTES)
    y = fila(y, "DOCENTE", [DOCENTE])
    y = fila(y, "ASIGNATURA", ["Programación Computacional III"])
    y = fila(y, "TRABAJO", ["Segundo avance — ParkUGB Monitor 2.0"])
    c.setFillColor(CLARO); c.rect(52, 84, W - 104, 48, stroke=0, fill=1)
    c.setFillColor(AZUL); c.rect(52, 130, W - 104, 2, stroke=0, fill=1)
    for x, et, val in ((64, "FECHA", "29/11/2026"), (250, "GRUPO", "A2SSPO1"), (420, "CICLO", "2 - 2026")):
        c.setFillColor(AZUL)
        espaciado(c, x, 118, et, "Helvetica-Bold", 6.5, 2.2)
        c.setFillColor(NAVY); c.setFont("Helvetica-Bold", 11); c.drawString(x, 99, val)


def pie(c, doc):
    c.setStrokeColor(colors.HexColor("#d5d9e8")); c.setLineWidth(.5); c.line(52, 46, W - 52, 46)
    c.setFont("Helvetica", 8); c.setFillColor(GRIS)
    c.drawString(52, 34, "ParkUGB Monitor 2.0 · Laboratorio 2 · Segundo avance")
    c.drawRightString(W - 52, 34, f"Página {doc.page}")


class Documento(BaseDocTemplate):
    def __init__(self, nombre, paginas):
        super().__init__(nombre, pagesize=letter, leftMargin=52, rightMargin=52, topMargin=56, bottomMargin=62,
                         title="ParkUGB Monitor 2.0 - Segundo avance", author="Equipo ParkUGB Monitor")
        marco = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="f")
        self.addPageTemplates([PageTemplate(id="portada", frames=[marco], onPage=portada, autoNextPageTemplate="cuerpo"),
                               PageTemplate(id="cuerpo", frames=[marco], onPage=pie)])
        self.paginas_encontradas = {}

    def afterFlowable(self, f):
        if isinstance(f, Titulo):
            self.paginas_encontradas[f.clave] = self.page


def contenido(paginas):
    s = []
    A = s.append
    entradas = []

    def h1(clave, texto, espacio=5.5):
        A(CondPageBreak(espacio * cm))
        entradas.append((clave, texto, 1)); A(Titulo(f"{clave}. {texto}", H1, clave))

    def h2(clave, texto):
        entradas.append((clave, texto, 2)); A(Titulo(f"{clave} {texto}", H2, clave))

    A(Spacer(1, 1)); A(PageBreak())          # portada vacía de flujo; el dibujo lo hace el PageTemplate
    A(Paragraph("Índice", H1))
    indice_pos = len(s)
    A(PageBreak())

    # 1
    h1("1", "Introducción")
    A(Paragraph("En la Universidad Gerardo Barrios (UGB) los conductores que ingresan al campus no saben si hay espacio disponible en los "
                "parqueos. Por eso recorren una zona tras otra buscando un lugar y, en muchos casos, cuando llegan descubren que ya está lleno. "
                "Esto genera tráfico dentro del campus, pérdida de tiempo y retrasos. Además, el parqueo no tenía un mecanismo de supervisión: "
                "nadie avisaba al personal de seguridad de la entrada cuando el parqueo se llenaba.", P))
    A(Paragraph("ParkUGB Monitor 2.0 da solución a este problema con una aplicación web de monitoreo en tiempo real. En el primer avance se "
                "entregó el prototipo del panel en vivo: mapa de espacios, contadores, porcentaje de ocupación por zona, simulador de sensores y alerta "
                "de parqueo lleno con recomendación de zona de espera. <b>En este segundo avance</b> el sistema se convirtió en una aplicación completa: "
                "inicio de sesión para cinco tipos de usuario, zona de motocicletas, espacios prioritarios para personas con discapacidad y mujeres "
                "embarazadas, reservas de espacios para visitas registradas por los vigilantes, registro de mantenimiento y construcción, base de datos "
                "SQLite con historial y estadísticas, alertas de voz y un asistente virtual (Gerardo Bot).", P))
    A(Paragraph("Los usuarios identificados son:", PL))
    A(KeepTogether(vinetas([
        "<b>Estudiantes y docentes:</b> consultan dónde hay espacio antes de recorrer el campus.",
        "<b>Vigilantes:</b> reciben la alerta de parqueo lleno, registran entradas y salidas y reservan espacios para visitas.",
        "<b>Encargados de monitoreo:</b> supervisan el uso, consultan estadísticas y administran el mantenimiento de espacios.",
        "<b>Administradores:</b> gestionan las cuentas de usuario y tienen acceso a todas las funciones."])))

    # 2
    h1("2", "Objetivos")
    h2("2.1", "Objetivo general")
    A(Paragraph("Desarrollar una aplicación web, programada en Python, que monitoree en tiempo real la ocupación de los parqueos de la UGB y "
                "reduzca el tiempo que los conductores pierden buscando un espacio, alertando a los vigilantes cuando el parqueo se llene.", P))
    h2("2.2", "Objetivos específicos y su cumplimiento")
    A(tabla([
        ["Objetivo específico (primer avance)", "Estado", "Evidencia en el sistema"],
        ["Mostrar el estado de cada espacio (libre, ocupado o reservado) agrupado por zonas del campus.", "Cumplido", "Panel en vivo con mapa ilustrado del campus (cada espacio numerado, ampliable por zona), seis zonas y leyenda de colores."],
        ["Calcular y mostrar el porcentaje de ocupación de cada zona y del parqueo completo, de forma automática.", "Cumplido", "Barras y porcentajes por zona; actualización cada 2 segundos."],
        ["Alertar a los vigilantes cuando el parqueo se llene y recomendar una zona de espera.", "Cumplido", "Aviso en pantalla y alerta de voz (autos y motocicletas)."],
        ["Asignar a un docente que llega tarde el espacio reservado más cercano a su aula.", "Modificado", "Reemplazado por nuevas prioridades (ver sección 7)."],
        ["Registrar eventos y mostrar estadísticas de ocupación, como las horas pico.", "Cumplido", "Historial en SQLite, gráficas, hora pico y exportación a CSV."],
        ["Trabajar de forma colaborativa en un repositorio de GitHub, con aportes de todos los integrantes.", "En curso", "Repositorio ParkUGB-Monitor."],
    ], [7.2 * cm, 2.1 * cm, 7.6 * cm]))
    A(Spacer(1, 4))
    A(Paragraph("Objetivos añadidos en este avance: controlar el acceso al sistema según el rol del usuario, atender a motocicletas y a personas "
                "con necesidades de accesibilidad, y permitir que los vigilantes registren las visitas que reservan espacio.", P))

    # 3
    h1("3", "Delimitación del proyecto")
    A(Paragraph("<b>Lugar:</b> los parqueos del campus de la UGB, organizados ahora en seis zonas: cuatro de automóviles, una de motocicletas y "
                "una zona de espera.", P))
    A(Paragraph("<b>Tiempo:</b> desarrollo desde la formación de grupos hasta la presentación final en aula, con entregas el 15/11/2026 y el "
                "29/11/2026 y la feria de software el 01/12/2026.", P))
    A(tabla([
        ["Zona", "Nombre", "Espacios", "Vehículo", "Discapacidad", "Embarazadas", "Generales"],
        ["A", "Auditorio", "40", "Autos", "4", "4", "32"],
        ["B", "Edificio Hugo Lindo", "50", "Autos", "4", "4", "42"],
        ["C", "Edificio Gerardo Barrios", "150", "Autos", "6", "6", "138"],
        ["D", "Motocicletas", "30", "Motos", "—", "—", "30"],
        ["E", "Edificio de enfermería", "100", "Autos", "5", "5", "90"],
        ["F", "Zona de espera (cancha)", "40", "Espera", "—", "—", "40"],
        ["", "<b>Total</b>", "<b>410</b>", "", "<b>19</b>", "<b>19</b>", "<b>372</b>"],
    ], [1.2 * cm, 4.9 * cm, 1.9 * cm, 1.9 * cm, 2.4 * cm, 2.4 * cm, 2.2 * cm]))
    A(Spacer(1, 6))
    h2("3.1", "Alcance (lo que sí incluye)")
    A(KeepTogether(vinetas([
        "Panel web en vivo con el mapa de espacios, contadores, porcentaje por zona y alertas.",
        "Inicio de sesión con cinco roles: estudiante, docente, vigilante, monitoreo y administrador.",
        "Simulador de sensores con tres escenarios: flujo normal, hora pico y salida.",
        "Zona de motocicletas y espacios prioritarios para personas con discapacidad y mujeres embarazadas.",
        "Reserva de espacios para visitas, registrada por un vigilante, con historial de reservas.",
        "Registro de mantenimiento y construcción de espacios, con alerta en el panel.",
        "Recomendación de zona de espera, alertas de voz y asistente virtual Gerardo Bot.",
        "Historial, registro de eventos, gráficas de ocupación y administración de usuarios."])))
    h2("3.2", "Fuera del alcance")
    A(KeepTogether(vinetas([
        "Cobro de parqueo, control de acceso con barreras o reconocimiento de placas.",
        "Aplicación móvil nativa: el sistema funciona en el navegador.",
        "Otros campus o parqueos fuera de la UGB."])))
    A(Paragraph("Los datos de ocupación siguen siendo simulados. La fuente de datos está separada del resto del código, por lo que puede "
                "sustituirse más adelante por sensores reales sin reescribir el sistema.", P))

    # 4
    h1("4", "Justificación de las tecnologías")
    A(Paragraph("Todas las librerías son libres y gratuitas. El sistema combina componentes que pide la materia: interfaz web, análisis y "
                "visualización de datos, y automatización de procesos (alertas, recomendaciones y asistente virtual). El sistema no depende de APIs externas ni de modelos de inteligencia artificial: Gerardo Bot es un asistente basado en reglas, procesamiento de texto y estadística (regresión lineal sobre las lecturas recientes) que pronostica cuándo se llena cada zona y recomienda la mejor opción.", P))
    A(tabla([
        ["Tecnología", "Para qué se usa", "Por qué se eligió"],
        ["Python 3", "Lenguaje principal de todo el proyecto.", "Es el lenguaje de la materia, es legible y tiene librerías para interfaz y datos."],
        ["Streamlit", "Interfaz web: login, panel en vivo y formularios.", "Permite construir un panel web que se actualiza solo (cada 2 segundos) usando únicamente Python."],
        ["SQLite", "Base de datos: usuarios, reservas, mantenimientos, historial y eventos.", "Viene incluida con Python, no requiere instalar un servidor y guarda todo en un solo archivo (datos/parkugb.db)."],
        ["Pandas", "Estadísticas del historial: promedios y hora pico.", "Facilita calcular promedios, horas pico y tablas a partir de los registros de ocupación."],
        ["hashlib (PBKDF2)", "Protección de contraseñas.", "Biblioteca estándar de Python: guarda las contraseñas con sal y no en texto plano."],
        ["Web Speech API", "Alertas de voz y voz de Gerardo Bot.", "Está incluida en el navegador: no requiere internet ni una API de pago."],
        ["Pytest", f"{PRUEBAS} pruebas automáticas de la lógica y la interfaz.", "Comprueba que las reservas, el mantenimiento, el login y las alertas funcionan correctamente."],
        ["Git y GitHub", "Control de versiones y trabajo colaborativo.", "Permite que los cuatro integrantes trabajen y se vean los aportes de cada uno."],
        ["Visual Studio Code", "Editor de código del equipo.", "Gratuito, integra terminal, depurador y Git."],
    ], [3.2 * cm, 5.5 * cm, 8.2 * cm]))

    # 5
    h1("5", "Requerimientos del proyecto", espacio=14)
    A(Paragraph("Cada requerimiento conserva el identificador del primer avance y su estado se actualizó. Los requerimientos RF12 a RF20 son nuevos.", P))
    h2("5.1", "Requerimientos funcionales")
    rf = [
        ["ID", "Requerimiento", "Prioridad", "Estado"],
        ["RF01", "Mostrar en tiempo real el estado de cada espacio (libre, ocupado, reservado) por zona.", "Alta", "Completado"],
        ["RF02", "Mostrar contadores de espacios disponibles, ocupados, reservados y en mantenimiento.", "Alta", "Completado"],
        ["RF03", "Calcular y mostrar el porcentaje de ocupación de cada zona.", "Alta", "Completado"],
        ["RF04", "Alertar cuando el parqueo se llene y recomendar la zona de espera.", "Alta", "Completado"],
        ["RF05", "Simular sensores con escenarios de flujo normal, hora pico y salida.", "Alta", "Completado"],
        ["RF06", "Reservar espacios para docentes y distinguirlos en el mapa.", "Media", "Modificado (reservas para visitas)"],
        ["RF07", "Asignar al docente que llega tarde el espacio más cercano a su aula.", "Alta", "Modificado (descartado)"],
        ["RF08", "Registrar eventos (zona llena, reservas, mantenimiento) y mostrar el historial.", "Media", "Completado"],
        ["RF09", "Mostrar gráficas de ocupación y horas pico.", "Media", "Completado"],
        ["RF10", "Validar entradas del usuario y manejar errores.", "Media", "Completado"],
        ["RF11", "Permitir configurar zonas, espacios y umbrales de alerta.", "Baja", "Parcial (zonas y mantenimiento)"],
        ["RF12", "Iniciar sesión con cinco roles y mostrar a cada uno solo sus opciones.", "Alta", "Nuevo · Completado"],
        ["RF13", "Zona D de motocicletas con su propio contador y alerta de zona llena.", "Alta", "Nuevo · Completado"],
        ["RF14", "Espacios prioritarios para personas con discapacidad y mujeres embarazadas.", "Alta", "Nuevo · Completado"],
        ["RF15", "Reservar parqueo con solo nombre y día (el sistema asigna el espacio), con registro y estados.", "Alta", "Nuevo · Completado"],
        ["RF23", "Menú de clic derecho sobre cada espacio (Libre, Mantenimiento, Reserva) con opciones distintas según el rol.", "Alta", "Nuevo · Completado"],
        ["RF16", "Registrar manualmente entradas y salidas por zona y categoría.", "Media", "Nuevo · Completado"],
        ["RF17", "Marcar espacios en mantenimiento o construcción con alerta en el panel.", "Alta", "Nuevo · Completado"],
        ["RF18", "Asistente virtual Gerardo Bot con respuestas por texto y voz.", "Media", "Nuevo · Completado"],
        ["RF19", "Alertas de voz cuando el parqueo de autos o de motos se llena.", "Media", "Nuevo · Completado"],
        ["RF20", "Administrar usuarios: crear cuentas, activar o desactivar y cambiar contraseñas.", "Media", "Nuevo · Completado"],
        ["RF21", "Calle de abordaje y buses: bahía para que Uber o taxi dejen a los estudiantes (máximo 2 minutos) y 3 lugares para buses.", "Alta", "Nuevo · Completado"],
        ["RF22", "Los docentes registran excursiones (día, hora, buses y estudiantes); vigilantes y monitoreo las consultan y el mapa marca los buses.", "Alta", "Nuevo · Completado"],
    ]
    A(tabla(rf, [1.3 * cm, 10.0 * cm, 1.8 * cm, 3.8 * cm]))
    A(Spacer(1, 6))
    h2("5.2", "Requerimientos no funcionales")
    rnf = [
        ["ID", "Requerimiento", "Prioridad"],
        ["RNF01", "Rendimiento: la información se actualiza automáticamente cada 2 segundos, con 410 espacios, sin retrasos perceptibles.", "Alta"],
        ["RNF02", "Usabilidad: interfaz clara, con colores y alertas que se entiendan a primera vista.", "Alta"],
        ["RNF03", "Reproducibilidad: el proyecto se instala y ejecuta siguiendo el README, con entorno virtual y requirements.txt.", "Alta"],
        ["RNF04", "Colaboración: control de versiones en GitHub con commits de todos los integrantes.", "Alta"],
        ["RNF05", "Mantenibilidad: código modular, con la fuente de datos separada de la interfaz y de la lógica.", "Media"],
        ["RNF06", "Compatibilidad: funciona en Windows, macOS y Linux, y en los navegadores modernos.", "Media"],
        ["RNF07", "Documentación: README, manual de usuario y documentación técnica.", "Media"],
        ["RNF08", "Seguridad: las contraseñas se guardan con PBKDF2-SHA256 y sal, y cada rol solo accede a sus funciones.", "Alta"],
        ["RNF09", "Adaptabilidad: el diseño se adapta al tema claro u oscuro del dispositivo.", "Baja"],
        ["RNF10", "Autonomía: el sistema y la voz funcionan sin internet; Gerardo Bot y el análisis de tendencias también funcionan sin internet.", "Media"],
    ]
    A(tabla(rnf, [1.5 * cm, 13.6 * cm, 1.8 * cm]))

    # 6
    h1("6", "Aplicación entregada")
    A(Paragraph("La funcionalidad ejecutable de este segundo avance es la aplicación completa. Al abrirla se muestra la pantalla de inicio de sesión "
                "con un acceso para cada tipo de usuario; una vez dentro, un menú lateral muestra las opciones del rol.", P))
    A(tabla([
        ["Rol", "Usuario / contraseña de demostración", "Opciones del menú"],
        ["Estudiante", "estudiante / Estudiante123", "Panel, Gerardo Bot"],
        ["Docente", "docente / Docente123", "Panel, Excursiones, Gerardo Bot"],
        ["Vigilante", "vigilante / Vigilante123", "Panel, Vigilantes, Reservas, Excursiones (consulta), Gerardo Bot"],
        ["Monitoreo", "monitor / Monitor123", "Panel, Reservas, Mantenimiento, Excursiones (consulta), Historial, Gerardo Bot"],
        ["Administrador", "admin / Admin123", "Todas, incluida la administración de usuarios"],
    ], [3.0 * cm, 5.4 * cm, 8.5 * cm]))
    A(Spacer(1, 5))
    A(Paragraph("<b>Cómo ejecutarlo:</b> crear el entorno virtual, instalar las librerías con <font face='Courier'>pip install -r requirements.txt</font> y ejecutar "
                "<font face='Courier'>streamlit run app.py</font>. Las instrucciones completas están en el archivo README.md del repositorio.", P))

    # 7
    h1("7", "Cambios respecto al primer avance")
    A(Paragraph("Durante el desarrollo se redefinieron algunas prioridades del sistema. Para que este informe sea consecuente con el primer avance, "
                "se documentan a continuación todos los cambios.", P))
    A(tabla([
        ["Aspecto", "Primer avance", "Segundo avance", "Motivo"],
        ["Docentes", "Espacios reservados para docentes en las zonas A, B, C y D, y asignación del espacio más cercano al aula (RF06 y RF07).",
         "Los docentes ya no tienen espacios propios ni asignación. Ahora programan sus excursiones en la pestaña Excursiones, y los buses usan la calle de abordaje.",
         "Se priorizó a estudiantes, visitas, personas con discapacidad y mujeres embarazadas."],
        ["Reservas", "Reserva de espacios para docentes.", "Reservas simples: solo nombre y día, el sistema asigna el parqueo y queda un registro; también con clic derecho en el panel.",
         "Control de las visitas desde la entrada."],
        ["Zonas", "A 40, B 40, C 150, D Enfermería 90 y E Espera 40.", "A 40, B 50, C 150, D Motocicletas 30, E Enfermería 100 y F Espera 40 (410 espacios).",
         "Se agregó la zona de motocicletas y se ajustaron las capacidades."],
        ["Espacios prioritarios", "No existían.", "Discapacidad y embarazadas en las zonas de autos (19 y 19), fijos y no reservables.", "Accesibilidad."],
        ["Usuarios", "Sin inicio de sesión.", "Cinco roles con contraseñas protegidas y permisos por rol.", "Cada usuario necesita funciones distintas."],
        ["Persistencia", "Datos solo en memoria.", "Base de datos SQLite incluida en el repositorio.", "Historial, reservas y cuentas permanentes."],
        ["Mantenimiento", "No existía.", "Marcar rangos de espacios en mantenimiento o construcción, con alerta en el panel.", "Obras y reparaciones en el parqueo."],
    ], [2.6 * cm, 4.6 * cm, 5.5 * cm, 4.2 * cm]))

    # 8
    h1("8", "Descripción de funcionalidades")
    funcs = [
        ("Inicio de sesión por rol", "Cinco accesos. Si el usuario elige un acceso que no corresponde a su cuenta, el sistema se lo indica. Las cuentas se pueden desactivar."),
        ("Panel en vivo", "Tarjetas de autos, motocicletas, accesibles, embarazadas, reservados y en mantenimiento; aviso verde o rojo según haya espacio; ocupación por zona; mapa ilustrado del campus con cada espacio numerado (A-001…) que se amplía al elegir una zona; últimas alertas."),
        ("Reservas", "Solo se escribe el nombre (por ejemplo, Visita del Ministerio de Educación) y el día; el sistema asigna el parqueo. Las reservas de otro día se activan solas ese día. Estados: Reservada, Finalizada y Cancelada; el registro se filtra y descarga en CSV. También se reserva con clic derecho sobre un espacio del panel."), ("Clic derecho en el panel", "Vigilantes, monitoreo y administrador seleccionan uno o varios espacios y eligen Libre, Mantenimiento o Reserva; cada rol ve solo sus opciones y el servidor las valida de nuevo."),
        ("Registro de vigilantes", "Entradas y salidas manuales por zona y categoría (general, discapacidad, embarazada)."),
        ("Mantenimiento y construcción", "Se bloquean rangos de espacios (por ejemplo, zona C del 1 al 4). Salen en amarillo con la leyenda «en mantenimiento», dejan de contarse como disponibles y aparecen en una alerta del panel."),
        ("Historial y estadísticas", "Ocupación media, hora pico, gráficas, eventos recientes y descarga en CSV."),
        ("Administración de usuarios", "Crear cuentas, activar o desactivar y cambiar contraseñas."),
        ("Alertas de voz", "Aviso hablado cuando el parqueo de autos o el de motocicletas se llena; se repite cada 30 segundos mientras siga lleno."),
        ("Gerardo Bot", "Asistente virtual animado que responde por texto y voz sobre espacios libres, zonas, motocicletas, accesibles, reservas y mantenimiento."),
        ("Diseño", "Logo animado, menú lateral y tema claro u oscuro automático según el dispositivo."),
    ]
    A(tabla([["Funcionalidad", "Descripción"]] + [[f"<b>{a}</b>", b] for a, b in funcs], [4.2 * cm, 12.7 * cm]))

    # 9
    h1("9", "Arquitectura y base de datos")
    A(Paragraph("El proyecto se organiza por capas, igual que en el primer avance: <b>datos</b> (configuración y SQLite), <b>fuente_datos</b> (simulador de "
                "sensores), <b>logica</b> (reglas sin Streamlit, fáciles de probar) e <b>interfaz</b> (HTML, páginas y voz). El estado de los espacios se "
                "comparte en el servidor para que todos los usuarios conectados vean lo mismo.", P))
    A(tabla([
        ["Tabla", "Contenido"],
        ["usuarios", "Cuentas: usuario, nombre, rol, contraseña protegida (sal y hash) y estado activo."],
        ["reservas", "Reservas: nombre, día, zona, espacio asignado, estado y quién la registró."],
        ["mantenimientos", "Rangos de espacios en mantenimiento o construcción, motivo, estado y quién lo registró."],
        ["historial", "Ocupación registrada periódicamente, para las gráficas y la hora pico."],
        ["eventos", "Alertas y movimientos: zona llena, reservas, mantenimientos y registros manuales."],
    ], [3.4 * cm, 13.5 * cm]))

    # 10
    h1("10", "Pruebas realizadas")
    A(Paragraph(f"Se escribieron {PRUEBAS} pruebas automáticas con pytest y todas pasan. Verifican los cupos y totales por zona, la zona de motocicletas, "
                "las categorías de entrada y salida, las reglas de reserva, el mantenimiento de espacios (rangos, traslapes y reservas activas), la "
                "validación del formulario, las alertas de voz, el asistente, la autenticación, la base de datos y el recorrido de cada página con cada "
                "rol, incluidos los botones de volver y cerrar sesión.", P))

    # 11
    h1("11", "Conclusiones")
    A(Paragraph("El sistema cumple con monitorear el parqueo en tiempo real, controlar el acceso por roles, atender motocicletas y espacios prioritarios y "
                "registrar las reservas de visitas y el mantenimiento. Como trabajo futuro se propone conectar sensores reales en lugar del simulador, "
                "usar los datos reales del campus y ofrecer la aplicación dentro del portal del estudiante.", P))

    # anexos
    A(PageBreak())
    h1("12", "Anexos: capturas de pantalla")
    caps = ["Pantalla de inicio de sesión con los cinco accesos", "Panel en vivo (tema claro)", "Panel en vivo (tema oscuro)",
            "Zona D de motocicletas y espacios prioritarios", "Menú de clic derecho en el panel", "Reservas: nombre, día y registro",
            "Registro de entradas y salidas (vigilante)", "Mantenimiento: marcar espacios", "Panel con alerta de mantenimiento",
            "Historial y estadísticas", "Administración de usuarios", "Gerardo Bot", "Alerta de parqueo lleno", "Menú lateral y cierre de sesión"]
    for i, c in enumerate(caps, 1):
        ruta = f"capturas/{i:02d}.png"
        if os.path.exists(ruta):
            w, h = PILImage.open(ruta).size
            esc = min(15 * cm / w, 8.5 * cm / h)
            A(KeepTogether([Paragraph(f"<b>Captura {i}.</b> {c}", PL), Spacer(1, 3), Image(ruta, width=w * esc, height=h * esc), Spacer(1, 10)]))
        else:
            caja = Table([[Paragraph(f"<b>Captura {i}.</b> {c}<br/><br/>[Insertar aquí la captura de pantalla]", ParagraphStyle("x", parent=P, alignment=1))]],
                         colWidths=[16.9 * cm], rowHeights=[4.6 * cm])
            caja.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), .8, GRIS), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
            A(KeepTogether([caja, Spacer(1, 8)]))
    return s, entradas, indice_pos


def construir():
    paginas = {}
    for _ in range(2):          # primera pasada: ubica los títulos; segunda: escribe el índice con sus páginas
        doc = Documento(SALIDA, paginas)
        hist, entradas, pos = contenido(paginas)
        hist.insert(pos, Indice(entradas, paginas))
        doc.build(hist)
        paginas = dict(doc.paginas_encontradas)
    print("Informe generado:", SALIDA)


if __name__ == "__main__":
    construir()
