"""Genera el informe del segundo avance en Word (.docx) usando la portada del primer avance como plantilla.
Uso (desde la raíz del proyecto):   python3 tools/generar_word.py
Si existen capturas/01.png ... 14.png se insertan en los anexos; si no, quedan recuadros para pegarlas en Word."""
import os
import re
import shutil
import subprocess
import tempfile
import zipfile
from xml.sax.saxutils import escape

BASE = "tools/portada_base.docx"
SALIDA = "docs/Informe_Entrega2_ParkUGB_Monitor_2.0.docx"
PRUEBAS = 85
AZUL, NAVY, TXT, BORDE, CLARO = "1C21D1", "0F1240", "1F2937", "D5D9E8", "EEF0FF"
ANCHO = 9840          # ancho útil de la página en DXA (márgenes de 1200)

# ------------------------------------------------------------------ XML helpers
def runs(texto, size=22, color=TXT, bold=False, italic=False):
    """Convierte «**negrita**» en runs de Word."""
    out = []
    for i, parte in enumerate(re.split(r"\*\*", texto)):
        if not parte:
            continue
        b = bold or i % 2 == 1
        out.append(f'<w:r><w:rPr>{"<w:b/><w:bCs/>" if b else ""}{"<w:i/>" if italic else ""}<w:color w:val="{color}"/>'
                   f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/></w:rPr><w:t xml:space="preserve">{escape(parte)}</w:t></w:r>')
    return "".join(out)


def p(texto, jc="both", before=0, after=120, size=22, keep=False, color=TXT, bold=False, line=276):
    return (f'<w:p><w:pPr>{"<w:keepNext/>" if keep else ""}<w:spacing w:before="{before}" w:after="{after}" w:line="{line}" w:lineRule="auto"/>'
            f'<w:jc w:val="{jc}"/></w:pPr>{runs(texto, size, color, bold)}</w:p>')


def h1(texto):
    return f'<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t xml:space="preserve">{escape(texto)}</w:t></w:r></w:p>'


def h2(texto):
    return f'<w:p><w:pPr><w:pStyle w:val="Heading2"/></w:pPr><w:r><w:t xml:space="preserve">{escape(texto)}</w:t></w:r></w:p>'


def vinetas(items):
    return "".join(f'<w:p><w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="2"/></w:numPr><w:spacing w:after="60" w:line="276" w:lineRule="auto"/></w:pPr>'
                   f'{runs(i)}</w:p>' for i in items)


def salto():
    return '<w:p><w:r><w:br w:type="page"/></w:r></w:p>'


def celda(texto, ancho, header, zebra, size):
    sh = f'<w:shd w:val="clear" w:color="auto" w:fill="{AZUL}"/>' if header else (f'<w:shd w:val="clear" w:color="auto" w:fill="{CLARO}"/>' if zebra else "")
    parrafos = "".join(
        f'<w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="252" w:lineRule="auto"/></w:pPr>{runs(t, size, "FFFFFF" if header else TXT, bold=header)}</w:p>'
        for t in str(texto).split("\n"))
    return (f'<w:tc><w:tcPr><w:tcW w:w="{ancho}" w:type="dxa"/>{sh}<w:vAlign w:val="center"/></w:tcPr>{parrafos}</w:tc>')


def tabla(filas, pesos, header=True, size=19):
    total = sum(pesos)
    ws = [round(ANCHO * w / total) for w in pesos]
    ws[-1] += ANCHO - sum(ws)
    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in ws)
    filas_xml = ""
    for i, fila in enumerate(filas):
        es_h = header and i == 0
        tr = '<w:trPr><w:cantSplit/>' + ('<w:tblHeader/>' if es_h else '') + '</w:trPr>'
        filas_xml += f'<w:tr>{tr}' + "".join(celda(c, w, es_h, header and i % 2 == 0 and i > 0, size) for c, w in zip(fila, ws)) + '</w:tr>'
    b = f'w:val="single" w:sz="4" w:space="0" w:color="{BORDE}"'
    return (f'<w:tbl><w:tblPr><w:tblW w:w="{ANCHO}" w:type="dxa"/><w:tblBorders><w:top {b}/><w:left {b}/><w:bottom {b}/><w:right {b}/>'
            f'<w:insideH {b}/><w:insideV {b}/></w:tblBorders><w:tblLayout w:type="fixed"/>'
            '<w:tblCellMar><w:top w:w="70" w:type="dxa"/><w:left w:w="110" w:type="dxa"/><w:bottom w:w="70" w:type="dxa"/><w:right w:w="110" w:type="dxa"/></w:tblCellMar>'
            f'</w:tblPr><w:tblGrid>{grid}</w:tblGrid>{filas_xml}</w:tbl><w:p><w:pPr><w:spacing w:after="120"/></w:pPr></w:p>')


def captura(n, titulo, imagenes):
    ruta = f"capturas/{n:02d}.png"
    cap = p(f"**Captura {n}.** {titulo}", jc="left", after=60, keep=True)
    if os.path.exists(ruta):
        from PIL import Image
        w, h = Image.open(ruta).size
        esc = min(5.6e6 / w, 3.4e6 / h) if False else min(5486400 / w, 3200400 / h)     # máx. 6" x 3.5"
        cx, cy = int(w * esc), int(h * esc)
        rid = f"rIdCap{n}"
        imagenes[rid] = ruta
        dib = (f'<w:p><w:pPr><w:spacing w:after="200"/><w:jc w:val="center"/></w:pPr><w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">'
               f'<wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{100 + n}" name="captura{n}" descr="{escape(titulo)}"/>'
               '<wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/></wp:cNvGraphicFramePr>'
               '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
               f'<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:nvPicPr><pic:cNvPr id="{100 + n}" name="captura{n}"/><pic:cNvPicPr/></pic:nvPicPr>'
               f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
               f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic>'
               '</a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>')
        return cap + dib
    b = f'w:val="single" w:sz="6" w:space="0" w:color="9CA3AF"'
    caja = (f'<w:tbl><w:tblPr><w:tblW w:w="{ANCHO}" w:type="dxa"/><w:tblBorders><w:top {b}/><w:left {b}/><w:bottom {b}/><w:right {b}/></w:tblBorders>'
            f'<w:tblLayout w:type="fixed"/></w:tblPr><w:tblGrid><w:gridCol w:w="{ANCHO}"/></w:tblGrid><w:tr><w:trPr><w:cantSplit/><w:trHeight w:val="3600" w:hRule="atLeast"/></w:trPr>'
            f'<w:tc><w:tcPr><w:tcW w:w="{ANCHO}" w:type="dxa"/><w:vAlign w:val="center"/></w:tcPr>'
            f'<w:p><w:pPr><w:jc w:val="center"/></w:pPr>{runs("[Pegue aquí la captura de pantalla]", 20, "9CA3AF")}</w:p></w:tc></w:tr></w:tbl>'
            '<w:p><w:pPr><w:spacing w:after="160"/></w:pPr></w:p>')
    return cap + caja


# ------------------------------------------------------------------ contenido
def contenido(paginas, imagenes):
    C = []
    A = C.append
    entradas = []                       # (nivel, texto) para el índice

    def H1(t):
        entradas.append((1, t)); A(h1(t))

    def H2(t):
        entradas.append((2, t)); A(h2(t))

    A("@@INDICE@@")
    A(salto())

    H1("1. Introducción")
    A(p("En la Universidad Gerardo Barrios (UGB) los conductores que ingresan al campus no saben si hay espacio disponible en los parqueos. Por eso "
        "recorren una zona tras otra buscando un lugar y, en muchos casos, cuando llegan descubren que ya está lleno. Esto genera tráfico dentro del "
        "campus, pérdida de tiempo y retrasos. Además, el parqueo no tenía un mecanismo de supervisión: nadie avisaba al personal de seguridad de la "
        "entrada cuando el parqueo se llenaba."))
    A(p("ParkUGB Monitor 2.0 da solución a este problema con una aplicación web de monitoreo en tiempo real. En el primer avance se entregó el prototipo "
        "del panel en vivo: mapa de espacios, contadores, porcentaje de ocupación por zona, simulador de sensores y alerta de parqueo lleno con "
        "recomendación de zona de espera. **En este segundo avance** el sistema se convirtió en una aplicación completa: inicio de sesión para cinco "
        "tipos de usuario, zona de motocicletas, espacios prioritarios para personas con discapacidad y mujeres embarazadas, reservas de espacios para "
        "visitas registradas por los vigilantes, registro de mantenimiento y construcción, base de datos SQLite con historial y estadísticas, alertas "
        "de voz y un asistente virtual (Gerardo Bot)."))
    A(p("Los usuarios identificados son:", jc="left", after=60, keep=True))
    A(vinetas(["**Estudiantes y docentes:** consultan dónde hay espacio antes de recorrer el campus.",
               "**Vigilantes:** reciben la alerta de parqueo lleno, registran entradas y salidas y reservan espacios para visitas.",
               "**Encargados de monitoreo:** supervisan el uso, consultan estadísticas y administran el mantenimiento de espacios.",
               "**Administradores:** gestionan las cuentas de usuario y tienen acceso a todas las funciones."]))

    H1("2. Objetivos")
    H2("2.1 Objetivo general")
    A(p("Desarrollar una aplicación web, programada en Python, que monitoree en tiempo real la ocupación de los parqueos de la UGB y reduzca el tiempo "
        "que los conductores pierden buscando un espacio, alertando a los vigilantes cuando el parqueo se llene."))
    H2("2.2 Objetivos específicos y su cumplimiento")
    A(tabla([
        ["Objetivo específico (primer avance)", "Estado", "Evidencia en el sistema"],
        ["Mostrar el estado de cada espacio (libre, ocupado o reservado) agrupado por zonas del campus.", "Cumplido", "Panel en vivo con mapa ilustrado del campus (cada espacio numerado, ampliable por zona), seis zonas y leyenda de colores."],
        ["Calcular y mostrar el porcentaje de ocupación de cada zona y del parqueo completo, de forma automática.", "Cumplido", "Barras y porcentajes por zona; actualización cada 2 segundos."],
        ["Alertar a los vigilantes cuando el parqueo se llene y recomendar una zona de espera.", "Cumplido", "Aviso en pantalla y alerta de voz (autos y motocicletas)."],
        ["Asignar a un docente que llega tarde el espacio reservado más cercano a su aula.", "Modificado", "Reemplazado por nuevas prioridades (ver sección 7)."],
        ["Registrar eventos y mostrar estadísticas de ocupación, como las horas pico.", "Cumplido", "Historial en SQLite, gráficas, hora pico y exportación a CSV."],
        ["Trabajar de forma colaborativa en un repositorio de GitHub, con aportes de todos los integrantes.", "En curso", "Repositorio ParkUGB-Monitor."],
    ], [7.2, 2.1, 7.6]))
    A(p("Objetivos añadidos en este avance: controlar el acceso al sistema según el rol del usuario, atender a motocicletas y a personas con necesidades "
        "de accesibilidad, y permitir que los vigilantes registren las visitas que reservan espacio."))

    H1("3. Delimitación del proyecto")
    A(p("**Lugar:** los parqueos del campus de la UGB, organizados ahora en seis zonas: cuatro de automóviles, una de motocicletas y una zona de espera."))
    A(p("**Tiempo:** desarrollo desde la formación de grupos hasta la presentación final en aula, con entregas el 15/11/2026 y el 29/11/2026 y la feria "
        "de software el 01/12/2026."))
    A(tabla([
        ["Zona", "Nombre", "Espacios", "Vehículo", "Discapacidad", "Embarazadas", "Generales"],
        ["A", "Auditorio", "40", "Autos", "4", "4", "32"],
        ["B", "Edificio Hugo Lindo", "50", "Autos", "4", "4", "42"],
        ["C", "Edificio Gerardo Barrios", "150", "Autos", "6", "6", "138"],
        ["D", "Motocicletas", "30", "Motos", "—", "—", "30"],
        ["E", "Edificio de enfermería", "100", "Autos", "5", "5", "90"],
        ["F", "Zona de espera (cancha)", "40", "Espera", "—", "—", "40"],
        ["", "**Total**", "**410**", "", "**19**", "**19**", "**372**"],
    ], [1.2, 4.9, 1.9, 1.9, 2.4, 2.4, 2.2]))
    H2("3.1 Alcance (lo que sí incluye)")
    A(vinetas(["Panel web en vivo con el mapa de espacios, contadores, porcentaje por zona y alertas.",
               "Inicio de sesión con cinco roles: estudiante, docente, vigilante, monitoreo y administrador.",
               "Simulador de sensores con tres escenarios: flujo normal, hora pico y salida.",
               "Zona de motocicletas y espacios prioritarios para personas con discapacidad y mujeres embarazadas.",
               "Reserva de espacios para visitas, registrada por un vigilante, con historial de reservas.",
               "Registro de mantenimiento y construcción de espacios, con alerta en el panel.",
               "Recomendación de zona de espera, alertas de voz y asistente virtual Gerardo Bot.",
               "Historial, registro de eventos, gráficas de ocupación y administración de usuarios."]))
    H2("3.2 Fuera del alcance")
    A(vinetas(["Cobro de parqueo, control de acceso con barreras o reconocimiento de placas.",
               "Aplicación móvil nativa: el sistema funciona en el navegador.",
               "Otros campus o parqueos fuera de la UGB."]))
    A(p("Los datos de ocupación siguen siendo simulados. La fuente de datos está separada del resto del código, por lo que puede sustituirse más adelante "
        "por sensores reales sin reescribir el sistema.", before=80))

    H1("4. Justificación de las tecnologías")
    A(p("Todas las librerías son libres y gratuitas. El sistema combina componentes que pide la materia: interfaz web, análisis y visualización de datos, "
        "y automatización de procesos (alertas, recomendaciones y asistente virtual). El sistema no depende de APIs externas ni de modelos de inteligencia artificial: Gerardo Bot es un asistente basado en reglas, procesamiento de texto y estadística (regresión lineal sobre las lecturas recientes) que pronostica cuándo se llena cada zona y recomienda la mejor opción."))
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
    ], [3.2, 5.5, 8.2]))

    H1("5. Requerimientos del proyecto")
    A(p("Cada requerimiento conserva el identificador del primer avance y su estado se actualizó. Los requerimientos RF12 a RF20 son nuevos."))
    H2("5.1 Requerimientos funcionales")
    A(tabla([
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
    ], [1.3, 10.0, 1.8, 3.8]))
    H2("5.2 Requerimientos no funcionales")
    A(tabla([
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
    ], [1.5, 13.6, 1.8]))

    H1("6. Aplicación entregada")
    A(p("La funcionalidad ejecutable de este segundo avance es la aplicación completa. Al abrirla se muestra la pantalla de inicio de sesión con un acceso "
        "para cada tipo de usuario; una vez dentro, un menú lateral muestra las opciones del rol."))
    A(tabla([
        ["Rol", "Usuario / contraseña de demostración", "Opciones del menú"],
        ["Estudiante", "estudiante / Estudiante123", "Panel, Gerardo Bot"],
        ["Docente", "docente / Docente123", "Panel, Excursiones, Gerardo Bot"],
        ["Vigilante", "vigilante / Vigilante123", "Panel, Vigilantes, Reservas, Excursiones (consulta), Gerardo Bot"],
        ["Monitoreo", "monitor / Monitor123", "Panel, Reservas, Mantenimiento, Excursiones (consulta), Historial, Gerardo Bot"],
        ["Administrador", "admin / Admin123", "Todas, incluida la administración de usuarios"],
    ], [3.0, 5.4, 8.5]))
    A(p("**Cómo ejecutarlo:** crear el entorno virtual, instalar las librerías con pip install -r requirements.txt y ejecutar streamlit run app.py. "
        "Las instrucciones completas están en el archivo README.md del repositorio."))

    H1("7. Cambios respecto al primer avance")
    A(p("Durante el desarrollo se redefinieron algunas prioridades del sistema. Para que este informe sea consecuente con el primer avance, se documentan "
        "a continuación todos los cambios."))
    A(tabla([
        ["Aspecto", "Primer avance", "Segundo avance", "Motivo"],
        ["Docentes", "Espacios reservados para docentes en las zonas A, B, C y D, y asignación del espacio más cercano al aula (RF06 y RF07).",
         "Los docentes ya no tienen espacios propios ni asignación. Ahora programan sus excursiones en la pestaña Excursiones, y los buses usan la calle de abordaje.",
         "Se priorizó a estudiantes, visitas, personas con discapacidad y mujeres embarazadas."],
        ["Reservas", "Reserva de espacios para docentes.", "Reservas simples: solo nombre y día, el sistema asigna el parqueo y queda un registro; también con clic derecho en el panel.", "Control de las visitas desde la entrada."],
        ["Zonas", "A 40, B 40, C 150, D Enfermería 90 y E Espera 40.", "A 40, B 50, C 150, D Motocicletas 30, E Enfermería 100 y F Espera 40 (410 espacios).", "Se agregó la zona de motocicletas y se ajustaron las capacidades."],
        ["Espacios prioritarios", "No existían.", "Discapacidad y embarazadas en las zonas de autos (19 y 19), fijos y no reservables.", "Accesibilidad."],
        ["Usuarios", "Sin inicio de sesión.", "Cinco roles con contraseñas protegidas y permisos por rol.", "Cada usuario necesita funciones distintas."],
        ["Persistencia", "Datos solo en memoria.", "Base de datos SQLite incluida en el repositorio.", "Historial, reservas y cuentas permanentes."],
        ["Mantenimiento", "No existía.", "Marcar rangos de espacios en mantenimiento o construcción, con alerta en el panel.", "Obras y reparaciones en el parqueo."],
    ], [2.6, 4.6, 5.5, 4.2]))

    H1("8. Descripción de funcionalidades")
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
    A(tabla([["Funcionalidad", "Descripción"]] + [[f"**{a}**", b] for a, b in funcs], [4.2, 12.7]))

    H1("9. Arquitectura y base de datos")
    A(p("El proyecto se organiza por capas, igual que en el primer avance: **datos** (configuración y SQLite), **fuente_datos** (simulador de sensores), "
        "**logica** (reglas sin Streamlit, fáciles de probar) e **interfaz** (HTML, páginas y voz). El estado de los espacios se comparte en el servidor "
        "para que todos los usuarios conectados vean lo mismo."))
    A(tabla([
        ["Tabla", "Contenido"],
        ["usuarios", "Cuentas: usuario, nombre, rol, contraseña protegida (sal y hash) y estado activo."],
        ["reservas", "Reservas: nombre, día, zona, espacio asignado, estado y quién la registró."],
        ["mantenimientos", "Rangos de espacios en mantenimiento o construcción, motivo, estado y quién lo registró."],
        ["historial", "Ocupación registrada periódicamente, para las gráficas y la hora pico."],
        ["eventos", "Alertas y movimientos: zona llena, reservas, mantenimientos y registros manuales."],
    ], [3.4, 13.5]))

    H1("10. Pruebas realizadas")
    A(p(f"Se escribieron {PRUEBAS} pruebas automáticas con pytest y todas pasan. Verifican los cupos y totales por zona, la zona de motocicletas, las categorías "
        "de entrada y salida, las reglas de reserva, el mantenimiento de espacios (rangos, traslapes y reservas activas), la validación del formulario, las "
        "alertas de voz, el asistente, la autenticación, la base de datos y el recorrido de cada página con cada rol, incluidos los botones de volver y cerrar sesión."))

    H1("11. Conclusiones")
    A(p("El sistema cumple con monitorear el parqueo en tiempo real, controlar el acceso por roles, atender motocicletas y espacios prioritarios y registrar "
        "las reservas de visitas y el mantenimiento. Como trabajo futuro se propone conectar sensores reales en lugar del simulador, usar los datos reales "
        "del campus y ofrecer la aplicación dentro del portal del estudiante."))

    A(salto())
    H1("12. Anexos: capturas de pantalla")
    caps = ["Pantalla de inicio de sesión con los cinco accesos", "Panel en vivo (tema claro)", "Panel en vivo (tema oscuro)",
            "Zona D de motocicletas y espacios prioritarios", "Menú de clic derecho en el panel", "Reservas: nombre, día y registro",
            "Registro de entradas y salidas (vigilante)", "Mantenimiento: marcar espacios", "Panel con alerta de mantenimiento",
            "Historial y estadísticas", "Administración de usuarios", "Gerardo Bot", "Alerta de parqueo lleno", "Menú lateral y cierre de sesión"]
    for i, c in enumerate(caps, 1):
        A(captura(i, c, imagenes))

    # índice como campo TOC de Word, con el resultado ya calculado
    filas = []
    for k, (nivel, t) in enumerate(entradas):
        pag = paginas.get(t, "")
        sangria = 0 if nivel == 1 else 360
        campo_ini = ('<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> TOC \\o "1-2" \\h \\z \\u </w:instrText></w:r>'
                     '<w:r><w:fldChar w:fldCharType="separate"/></w:r>') if k == 0 else ""
        campo_fin = '<w:r><w:fldChar w:fldCharType="end"/></w:r>' if k == len(entradas) - 1 else ""
        filas.append(
            f'<w:p><w:pPr><w:tabs><w:tab w:val="right" w:leader="dot" w:pos="{ANCHO}"/></w:tabs><w:spacing w:before="{100 if nivel == 1 else 0}" w:after="40"/>'
            f'<w:ind w:left="{sangria}"/></w:pPr>{campo_ini}{runs(t, 22 if nivel == 1 else 21, NAVY, bold=nivel == 1)}'
            f'<w:r><w:tab/></w:r>{runs(str(pag), 21, NAVY)}{campo_fin}</w:p>')
    indice = f'<w:p><w:pPr><w:pStyle w:val="Heading1"/><w:outlineLvl w:val="9"/></w:pPr><w:r><w:t>Índice</w:t></w:r></w:p>' + "".join(filas)
    return [indice if x == "@@INDICE@@" else x for x in C]


# ------------------------------------------------------------------ ensamblado del .docx
ESTILOS = {
    "Heading1": f'<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/>'
                f'<w:pPr><w:keepNext/><w:spacing w:before="320" w:after="120"/><w:outlineLvl w:val="0"/></w:pPr>'
                f'<w:rPr><w:b/><w:bCs/><w:color w:val="{AZUL}"/><w:sz w:val="34"/><w:szCs w:val="34"/></w:rPr></w:style>',
    "Heading2": f'<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/>'
                f'<w:pPr><w:keepNext/><w:spacing w:before="200" w:after="80"/><w:outlineLvl w:val="1"/></w:pPr>'
                f'<w:rPr><w:b/><w:bCs/><w:color w:val="{NAVY}"/><w:sz w:val="26"/><w:szCs w:val="26"/></w:rPr></w:style>',
}


def armar(paginas):
    tmp = tempfile.mkdtemp()
    un = os.path.join(tmp, "un")
    zipfile.ZipFile(BASE).extractall(un)
    imagenes = {}
    cuerpo = "".join(contenido(paginas, imagenes))

    # portada: mismos textos del primer avance con los datos del segundo
    ruta = os.path.join(un, "word/document.xml")
    d = open(ruta, encoding="utf8").read()
    for viejo, nuevo in (("PRIMER AVANCE", "SEGUNDO AVANCE"), ("Primer avance — ParkUGB Monitor 2.0", "Segundo avance — ParkUGB Monitor 2.0"),
                         ("15/10/2026", "29/11/2026")):
        assert viejo in d, viejo
        d = d.replace(viejo, nuevo)
    sect_portada = re.search(r"<w:sectPr>.*?</w:sectPr>", d, re.S).group(0)
    d = d.replace(sect_portada, "")
    corte = (f'<w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="20" w:lineRule="exact"/><w:rPr><w:sz w:val="2"/></w:rPr>{sect_portada}</w:pPr></w:p>')
    sect_final = ('<w:sectPr><w:footerReference w:type="default" r:id="rIdPie"/><w:pgSz w:w="12240" w:h="15840"/>'
                  '<w:pgMar w:top="1200" w:right="1200" w:bottom="1200" w:left="1200" w:header="600" w:footer="560" w:gutter="0"/><w:docGrid w:linePitch="360"/></w:sectPr>')
    d = d.replace("</w:body>", corte + cuerpo + sect_final + "</w:body>")
    open(ruta, "w", encoding="utf8").write(d)

    # estilos de títulos
    rs = os.path.join(un, "word/styles.xml")
    st = open(rs, encoding="utf8").read()
    for sid, nuevo in ESTILOS.items():
        st = re.sub(r'<w:style [^>]*w:styleId="%s".*?</w:style>' % sid, nuevo, st, flags=re.S)
    open(rs, "w", encoding="utf8").write(st)

    # viñetas «•» (numId 2)
    rn = os.path.join(un, "word/numbering.xml")
    n = open(rn, encoding="utf8").read()
    abstracto = ('<w:abstractNum w:abstractNumId="2"><w:multiLevelType w:val="hybridMultilevel"/><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/>'
                 f'<w:lvlText w:val="•"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="500" w:hanging="260"/></w:pPr><w:rPr><w:color w:val="{AZUL}"/></w:rPr></w:lvl></w:abstractNum>')
    n = n.replace("<w:num ", abstracto + "<w:num ", 1).replace("</w:numbering>", '<w:num w:numId="2"><w:abstractNumId w:val="2"/></w:num></w:numbering>')
    open(rn, "w", encoding="utf8").write(n)

    # pie de página con número
    pie = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
           f'<w:p><w:pPr><w:pBdr><w:top w:val="single" w:sz="4" w:space="6" w:color="{BORDE}"/></w:pBdr><w:tabs><w:tab w:val="right" w:pos="{ANCHO}"/></w:tabs></w:pPr>'
           f'{runs("ParkUGB Monitor 2.0 · Laboratorio 2 · Segundo avance", 17, "6B7280")}<w:r><w:tab/></w:r>{runs("Página ", 17, "6B7280")}'
           '<w:r><w:rPr><w:color w:val="6B7280"/><w:sz w:val="17"/></w:rPr><w:fldChar w:fldCharType="begin"/></w:r>'
           '<w:r><w:rPr><w:color w:val="6B7280"/><w:sz w:val="17"/></w:rPr><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
           '<w:r><w:rPr><w:color w:val="6B7280"/><w:sz w:val="17"/></w:rPr><w:fldChar w:fldCharType="separate"/></w:r>'
           '<w:r><w:rPr><w:color w:val="6B7280"/><w:sz w:val="17"/></w:rPr><w:t>2</w:t></w:r>'
           '<w:r><w:rPr><w:color w:val="6B7280"/><w:sz w:val="17"/></w:rPr><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>')
    open(os.path.join(un, "word/footer1.xml"), "w", encoding="utf8").write(pie)

    # relaciones y tipos de contenido
    rr = os.path.join(un, "word/_rels/document.xml.rels")
    rel = open(rr, encoding="utf8").read()
    extra = '<Relationship Id="rIdPie" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>'
    os.makedirs(os.path.join(un, "word/media"), exist_ok=True)
    for rid, archivo in imagenes.items():
        destino = f"capt_{rid}.png"
        shutil.copy(archivo, os.path.join(un, "word/media", destino))
        extra += f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{destino}"/>'
    open(rr, "w", encoding="utf8").write(rel.replace("</Relationships>", extra + "</Relationships>"))
    rc = os.path.join(un, "[Content_Types].xml")
    ct = open(rc, encoding="utf8").read()
    ct = ct.replace("</Types>", '<Override ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml" PartName="/word/footer1.xml"/></Types>')
    open(rc, "w", encoding="utf8").write(ct)

    # título del documento
    rcore = os.path.join(un, "docProps/core.xml")
    core = open(rcore, encoding="utf8").read()
    core = re.sub(r"<dc:title>.*?</dc:title>", "<dc:title>ParkUGB Monitor 2.0 - Segundo avance</dc:title>", core)
    open(rcore, "w", encoding="utf8").write(core)

    os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
    if os.path.exists(SALIDA):
        os.remove(SALIDA)
    with zipfile.ZipFile(SALIDA, "w", zipfile.ZIP_DEFLATED) as z:       # [Content_Types].xml primero, sin entradas de carpeta
        z.write(os.path.join(un, "[Content_Types].xml"), "[Content_Types].xml")
        for raiz, _, archivos in os.walk(un):
            for a in archivos:
                completo = os.path.join(raiz, a)
                nombre = os.path.relpath(completo, un)
                if nombre != "[Content_Types].xml":
                    z.write(completo, nombre)
    shutil.rmtree(tmp)


def cuerpo_titulos(paginas):
    return "".join(contenido(paginas, {}))


def paginas_de_titulos():
    """Convierte el .docx a PDF y busca en qué página cae cada título (para el índice)."""
    try:
        subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", "/tmp/_word_pdf", SALIDA], capture_output=True, timeout=180)
        pdf = "/tmp/_word_pdf/" + os.path.basename(SALIDA).replace(".docx", ".pdf")
        n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout).group(1))
    except Exception:
        return {}
    textos = {i: subprocess.run(["pdftotext", "-f", str(i), "-l", str(i), "-layout", pdf, "-"], capture_output=True, text=True).stdout for i in range(3, n + 1)}
    pags = {}
    for t in re.findall(r'<w:pStyle w:val="Heading[12]"/></w:pPr><w:r><w:t xml:space="preserve">(.*?)</w:t>', "".join(contenido({}, {}))):
        t = t.replace("&amp;", "&")
        for i in range(3, n + 1):
            if any(linea.strip() == t for linea in textos[i].splitlines()):
                pags[t] = i
                break
    return pags


if __name__ == "__main__":
    armar({})
    pags = paginas_de_titulos()
    armar(pags)
    print("Informe Word generado:", SALIDA, "·", len(pags), "títulos con página")
