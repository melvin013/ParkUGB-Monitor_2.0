<p align="center"><img src="assets/logo.svg" alt="Logo ParkUGB Monitor 2.0" width="380"></p>

# ParkUGB Monitor 2.0

Sistema web de monitoreo de parqueos de la **Universidad Gerardo Barrios** · Programación Computacional III · Entrega 2 (Laboratorio 2).

## Integrantes
| Nombre | Carnet |
|---|---|
| Melvin Lizandro Castro Sorto | SMSS018725 |
| Luis Jeovanny Majano Rivera | SMSS025725 |
| Steven Moises Medrano Arbaiza | SMSS025425 |
| William Edgardo Vasquez Lopez | SMSS020525 |

## Descripción
ParkUGB Monitor 2.0 muestra en tiempo real el estado de cada espacio de parqueo del campus, avisa por voz y en pantalla cuando un parqueo se llena y permite gestionar reservas de visitas, mantenimientos de espacios y registros de los vigilantes. Los datos de ocupación son simulados (módulo `fuente_datos/`), que puede reemplazarse por sensores reales sin cambiar el resto del sistema.

**Funcionalidades**
- **5 tipos de inicio de sesión:** estudiante, docente, vigilante, monitoreo y administrador. Cada rol ve solo las opciones de su menú lateral. Las contraseñas se guardan con PBKDF2-SHA256 y sal.
- **Panel en vivo** (actualiza cada 2 s) con KPIs, porcentaje de ocupación por zona y alertas.
- **Mapa ilustrado del campus** (vista desde arriba, inspirado en la distribución real): los parqueos con cada espacio numerado (A-001, C-017…), autos en los ocupados y colores en vivo. Al elegir una zona, el mapa se **amplía** y muestra el número de cada espacio. El terreno junto a la cancha es el parqueo del Edificio de enfermería (E) e incluye motos (D) y zona de espera (F). La geometría vive en `datos/mapa.py` y el dibujo en `interfaz/mapa_svg.py`.
- **Zonas y capacidad:** A Auditorio (40), B Edificio Hugo Lindo (50), C Edificio Gerardo Barrios (150), **D Motocicletas (30)**, E Edificio de enfermería (100) y F Zona de espera (40).
- **Espacios prioritarios:** discapacidad ♿ y embarazadas 🤰 (fijos, no se reservan). Los docentes no tienen espacios propios: la prioridad son estudiantes, visitas, discapacidad y embarazadas.
- **Reservas simples:** solo se escribe el nombre (por ejemplo «Visita del Ministerio de Educación») y el día; el sistema asigna el parqueo. Las reservas de otro día se activan solas ese día. Hay registro histórico, estados (Reservada, Finalizada, Cancelada) y descarga en CSV.
- **Mantenimiento y construcción:** monitoreo y administrador marcan rangos de espacios (por ejemplo, zona C del 1 al 4). Salen en amarillo con «EN MANTENIMIENTO», dejan de contarse como disponibles y se muestran en una alerta del panel. Se guardan en la base de datos.
- **Registro manual de entradas y salidas** por zona y categoría (vigilantes).
- **Alertas de voz** («¡Atención, equipo UGB! Los parqueos de autos están llenos…») y **Gerardo Bot**, asistente virtual animado con voz alegre y dinámica, con un trato cálido y universitario. La voz elige la voz en español más natural del dispositivo y habla por frases con tono variado. Gerardo Bot es un asistente de **reglas y estadística** (sin IA externa): entiende texto libre, recuerda la conversación y pronostica la ocupación con los datos en vivo. La voz funciona sin internet (Web Speech API del navegador).
- **Iconos propios** (`interfaz/iconos.py`) con el mismo estilo de Gerardo Bot, en lugar de emojis del sistema: autos, motos, accesible, embarazada, mantenimiento, reservas y menú.
- **Logo animado** y diseño que se adapta al tema claro/oscuro del dispositivo.

## Clic derecho sobre los espacios (según el rol)
En el panel, los cuadros de cada espacio se pueden **seleccionar** (uno o varios) y, con **clic derecho** (o manteniendo presionado en el celular, o con los botones que aparecen arriba), sale un menú. Cada rol ve solo lo suyo y el servidor lo vuelve a validar:
| Rol | Opciones |
|---|---|
| Vigilante | **Libre** (libera un espacio ocupado o con reserva) y **Reserva** (nombre y día) |
| Monitoreo | **Libre** (termina un mantenimiento) y **Mantenimiento** |
| Administrador | Libre, Mantenimiento y Reserva |
| Estudiante y docente | Sin menú |
Es un componente propio (`interfaz/componente_espacios/index.html`, lógica en `logica/acciones.py`).

## Calle de abordaje, buses y excursiones
La calle principal ya no se usa para motos (están dentro del campus, zona D). Ahora tiene una **bahía de abordaje** para que Uber y taxi dejen a los estudiantes en máximo 2 minutos sin generar tráfico y **3 lugares para buses**. En el mapa se elige «Calle · abordaje y buses» para ampliarla.
- Los **docentes** (y el administrador) registran excursiones en la pestaña **Excursiones**: destino, fecha, horas, cantidad de buses (1 a 3) y estudiantes. No se pueden pasar de los 3 lugares si otra excursión coincide en el horario.
- **Vigilantes y monitoreo** consultan las excursiones; el panel avisa a todos «Excursiones de hoy» y el mapa marca los buses (reservado hasta 30 min antes de la salida y presente hasta el regreso).
- Constantes en `datos/config.py`: `LUGARES_BUSES`, `MINUTOS_ABORDAJE`, `ANTICIPACION_BUS`. Gerardo Bot responde sobre excursiones, buses y abordaje.

## Menú lateral
- **Resumen en vivo** (semáforo Hay espacio / Casi lleno / Lleno, autos y motos libres y zona recomendada), que se actualiza solo en todas las pestañas.
- **Contacto UGB**: Facebook (`ugboficial`), teléfono 2645 6500, sitio web y «Cómo llegar» en Google Maps. Los enlaces están en `CONTACTOS_UGB` (`datos/config.py`); para agregar otro basta una línea.
- **Cómo usar ParkUGB** (según el rol) y **Acerca del proyecto** (materia, grupo, docente y equipo).
- Colores del menú, incluido el selector «Escenario», configurados en `.streamlit/config.toml` (requiere Streamlit 1.46 o más nuevo: `pip install -U streamlit`).

## Gerardo Bot y el análisis de tendencias
Todo funciona sin internet y sin claves: no usa modelos de inteligencia artificial, sino **reglas, procesamiento de texto y estadística sencilla** sobre los datos en vivo del parqueo.
- **Entiende texto libre**: tolera errores de ortografía («audtorio», «cuantos libress»), reconoce nombres de zonas («Hugo Lindo», «enfermería») y sugiere «¿Quisiste decir…?» cuando no está seguro.
- **Recuerda la conversación**: «¿cómo está la zona B?» → «¿y ahí cuántos hay?» → «¿y la C?».
- **Pronostica**: «¿cuánto falta para que se llene la zona B?». Ajusta una recta (regresión lineal por mínimos cuadrados) a las últimas lecturas de espacios libres de cada zona y estima el ritmo de llenado.
- **Recomienda** la mejor zona con un índice de 0 a 100 (más espacios libres es mejor; baja si la zona se está llenando rápido), compara zonas («compara A y C»), da un resumen general y la hora pico del historial.
- Muestra su «razonamiento»: pasos de análisis, intención detectada y hora de los datos, y escribe la respuesta palabra por palabra.
- La tarjeta **Análisis de tendencias** del panel muestra la zona recomendada, la tendencia de cada zona y cuándo se llenaría. Código en `logica/analisis.py` y `logica/asistente.py`.

## Cuentas de demostración
| Tipo | Usuario | Contraseña |
|---|---|---|
| Estudiante | `estudiante` | `Estudiante123` |
| Docente | `docente` | `Docente123` |
| Vigilante | `vigilante` | `Vigilante123` |
| Monitoreo | `monitor` | `Monitor123` |
| Administrador | `admin` | `Admin123` |

## Librerías y versiones
| Librería | Uso | Versión |
|---|---|---|
| Python | lenguaje | VERSION_PYTHON |
| streamlit | interfaz web | VERSION_STREAMLIT |
| pandas | tablas y estadísticas | VERSION_PANDAS |
| pytest | pruebas automáticas | VERSION_PYTEST |
| sqlite3 | base de datos (incluida en Python) | — |

Para ver las versiones instaladas en su equipo: `python3 versiones.py`.

## Instalación y ejecución
**macOS / Linux**
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```
**Windows**
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```
Se abre el navegador en `http://localhost:8501`. La app se ejecuta con `streamlit run app.py`, no con el botón de ejecutar de VS Code. Pruebas: `python3 -m pytest`.

## Estructura
```
app.py            punto de entrada: login, pestañas y permisos
datos/            config.py (zonas, roles) y db.py (SQLite) + parkugb.db (base incluida)
fuente_datos/     simulador de sensores (reemplazable)
logica/           reglas sin Streamlit: ocupación, reservas, auth, asistente, análisis de tendencias, estado...
interfaz/         estilos, componentes HTML, mapa ilustrado (SVG), páginas y voz
tests/            pruebas automáticas
docs/             manual de usuario y documentación técnica
assets/           logos y mascota Gerardo Bot
```
