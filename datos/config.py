"""Configuración general: zonas, tipos de espacio, roles, textos y colores."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
AVATAR = RAIZ / "assets" / "gerardobot_avatar.png"
IMAGEN_BOT = RAIZ / "assets" / "gerardobot_solo.png"

# Tipos de espacio: normal (autos), moto, discapacidad, embarazada y espera.
# vehiculo: "carro", "moto" o "espera". cupos: cantidad de espacios de cada tipo; la suma es el total de la zona.
# Los espacios de discapacidad y embarazadas son prioritarios y fijos; el resto lo puede reservar un vigilante.
ZONAS = {
    "A": {"nombre": "Auditorio", "vehiculo": "carro",
          "cupos": {"discapacidad": 4, "embarazada": 4, "normal": 32}},                    # 40 espacios
    "B": {"nombre": "Edificio Hugo Lindo", "vehiculo": "carro",
          "cupos": {"discapacidad": 4, "embarazada": 4, "normal": 42}},                    # 50 espacios
    "C": {"nombre": "Edificio Gerardo Barrios", "vehiculo": "carro",
          "cupos": {"discapacidad": 6, "embarazada": 6, "normal": 138}},                   # 150 espacios
    "D": {"nombre": "Motocicletas", "vehiculo": "moto",
          "cupos": {"moto": 30}},                                                          # 30 espacios
    "E": {"nombre": "Edificio de enfermería", "vehiculo": "carro",
          "cupos": {"discapacidad": 5, "embarazada": 5, "normal": 90}},                    # 100 espacios
    "F": {"nombre": "Zona de espera (cancha)", "vehiculo": "espera",
          "cupos": {"espera": 40}},                                                        # 40 espacios
}
ZONA_ESPERA = "F"
ZONA_MOTOS = "D"
ZONAS_CARRO = [z for z, c in ZONAS.items() if c["vehiculo"] == "carro"]
ORDEN_TIPOS = ("discapacidad", "embarazada", "normal", "moto", "espera")
TIPO_GENERAL = {"carro": "normal", "moto": "moto"}

# probabilidad de que el simulador ocupe un espacio en cada escenario
ESCENARIOS = {"Flujo normal": 0.5, "Hora pico": 0.8, "Salida": 0.2}

VERDE, ROJO, AMARILLO, AZUL = "#10c98a", "#f2406a", "#f5a60a", "#3b82f6"

# ---------- Roles y permisos ----------
ROLES = {"estudiante": "Estudiante", "docente": "Docente", "vigilante": "Vigilante",
         "monitor": "Monitoreo", "administrador": "Administrador"}
PERMISOS = {  # pestañas visibles por rol
    "estudiante": ("panel", "bot"),
    "docente": ("panel", "excursiones", "bot"),
    "vigilante": ("panel", "vigilantes", "reservas", "excursiones", "bot"),
    "monitor": ("panel", "historial", "reservas", "mantenimiento", "excursiones", "bot"),
    "administrador": ("panel", "vigilantes", "reservas", "mantenimiento", "excursiones", "historial", "usuarios", "bot"),
}
ROLES_REGISTRAN = ("vigilante", "administrador")        # registran entradas/salidas y crean reservas
ROLES_MANTENIMIENTO = ("monitor", "administrador")      # marcan espacios en mantenimiento o construcción
ROLES_EXCURSIONES = ("docente", "administrador")       # programan excursiones; vigilantes y monitoreo solo las consultan
MOTIVOS_MANTENIMIENTO = ("Mantenimiento", "Construcción", "Limpieza", "Otro")

# Cuentas de demostración (usuario, nombre, rol, aula —no se usa—, contraseña)
USUARIOS_DEMO = [
    ("estudiante", "Estudiante Demo", "estudiante", None, "Estudiante123"),
    ("docente", "Docente Demo", "docente", None, "Docente123"),
    ("vigilante", "Vigilante Demo", "vigilante", None, "Vigilante123"),
    ("monitor", "Encargado de Monitoreo", "monitor", None, "Monitor123"),
    ("admin", "Administrador UGB", "administrador", None, "Admin123"),
]

FRASE_ALERTA = "¡Atención, equipo UGB! Los parqueos de autos están llenos. Vigilantes, por favor avisen a los conductores y diríjanlos a la zona de espera."
FRASE_ALERTA_MOTOS = "¡Atención, equipo UGB! El parqueo de motocicletas está lleno. Vigilantes, por favor avisen a los motociclistas."
FRASE_PRUEBA = "¡Hola, comunidad UGB! La voz de ParkUGB Monitor funciona de maravilla. ¡Vamos con toda!"
SALUDO_BOT = ("¡Hola! ¡Qué gusto saludarte! Soy Gerardo Bot, tu asistente virtual de la Universidad Gerardo Barrios. "
              "Pregúntame por los parqueos de autos y motos, los espacios accesibles, el mantenimiento o las zonas. ¡Aquí estoy para ayudarte!")
REPETIR_CADA = 30          # segundos entre repeticiones de la alerta de voz mientras siga lleno
INTERVALO_HISTORIAL = 10   # segundos entre registros del historial


# Contacto de la universidad que se muestra en el menú lateral: (icono, título, texto visible, enlace).
# Para agregar otro basta con añadir una línea aquí (iconos disponibles en interfaz/iconos.py).
CONTACTOS_UGB = (
    ("facebook", "Facebook", "ugboficial", "https://www.facebook.com/ugboficial"),
    ("telefono", "Teléfono", "2645 6500", "tel:+50326456500"),
    ("web", "Sitio web", "ugb.edu.sv", "https://ugb.edu.sv/quienes-somos/"),
    ("ubicacion", "Cómo llegar", "Ver en Google Maps", "https://www.google.com/maps/search/?api=1&query=Universidad+Gerardo+Barrios"),
)

# «Acerca del proyecto» (menú lateral)
PROYECTO = {
    "nombre": "ParkUGB Monitor 2.0",
    "materia": "Programación Computacional III · Ciclo 2-2026",
    "grupo": "A2SSPO1",
    "docente": "Ing. Willian Alexis Montes Girón",
    "equipo": ("Melvin Lizandro Castro Sorto", "Luis Jeovanny Majano Rivera",
               "Steven Moises Medrano Arbaiza", "William Edgardo Vasquez Lopez"),
}

# «Cómo usar»: qué hace cada pestaña (se muestran solo las que el rol puede ver)
AYUDA_PAGINAS = {
    "panel": "Mapa del campus en vivo: verde es libre y rojo ocupado. Toque una zona para ampliarla; la tarjeta de tendencias dice cuál conviene y cuándo se llena.",
    "vigilantes": "Registre la llegada y la salida de los vehículos.",
    "reservas": "Reserve parqueo con solo el nombre y el día (por ejemplo «Visita del Ministerio de Educación»): el sistema asigna el espacio.",
    "mantenimiento": "Marque espacios en mantenimiento o construcción y termínelos cuando acaben.",
    "historial": "Gráficas de ocupación, hora pico, eventos y descarga en CSV.",
    "usuarios": "Cree, edite y desactive cuentas.",
    "excursiones": "Los docentes registran sus excursiones (día, hora y buses); vigilantes y monitoreo ven cuándo habrá buses en la calle.",
    "bot": "Pregunte a Gerardo Bot por zonas, motos, pronósticos o dónde estacionar.",
}


# ---------- Calle de abordaje y buses (calle principal, fuera del parqueo) ----------
# Esa calle ya no se usa para motos (están dentro del campus, zona D): queda una bahía para que Uber o taxi dejen a los
# estudiantes sin generar tráfico y lugares para los buses de las excursiones.
LUGARES_BUSES = 3                 # buses que caben a la vez en la calle
MINUTOS_ABORDAJE = 2              # tiempo máximo para subir o bajar a un estudiante en la bahía de abordaje
ANTICIPACION_BUS = 30             # minutos antes de la salida en que el bus ya espera en la calle
