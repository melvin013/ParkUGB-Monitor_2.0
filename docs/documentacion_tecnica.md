# Documentación técnica · ParkUGB Monitor 2.0

## Arquitectura por capas
- `datos/`: configuración (zonas, cupos, roles, permisos) y acceso a SQLite.
- `fuente_datos/`: simulador de sensores. Para usar sensores reales basta con producir la misma lista de espacios `{id, zona, tipo, ocupado, reserva, mantenimiento}`.
- `logica/`: reglas puras (sin Streamlit), por eso son probables con pytest.
- `interfaz/`: HTML/CSS, mapa ilustrado SVG (`mapa_svg.py`), páginas y voz.
- `interfaz/iconos.py`: iconos propios en SVG (sin emojis).
- `logica/acciones.py`: acciones del clic derecho (Libre, Mantenimiento, Reserva) con permisos por rol validados en el servidor.
- `interfaz/componente_espacios/index.html` y `interfaz/espacios_menu.py`: componente de Streamlit (protocolo estándar de componentes) con selección de espacios y menú contextual.
- `logica/excursiones.py`: excursiones de los docentes, validación y límite de buses en la calle (3 lugares) según el horario.
- `logica/analisis.py`: análisis de tendencias (regresión lineal sobre las últimas lecturas), pronóstico de llenado por zona, índice de recomendación y observaciones.
- `datos/mapa.py`: geometría del mapa (bloques de espacios por zona, numeración y vistas ampliadas).

## Base de datos (SQLite, `datos/parkugb.db`)
`usuarios`, `reservas`, `mantenimientos`, `historial`, `eventos`. Si ocurre un error de base de datos la app no se detiene: las funciones devuelven valores vacíos y registran el error.

## Estado compartido
`logica/estado.py` guarda los espacios en memoria del servidor (con `RLock`), de modo que todos los usuarios conectados ven lo mismo. La simulación avanza como máximo una vez cada 1.5 s aunque haya varias sesiones.

## Seguridad
Contraseñas con PBKDF2-HMAC-SHA256, sal aleatoria de 16 bytes y 120 000 iteraciones. Cada rol solo recibe las pestañas de `PERMISOS`; las reservas solo las crean vigilantes y administradores.

## Reglas de negocio
- Tipos de espacio: normal, moto, discapacidad, embarazada y espera. Los docentes no tienen espacios propios.
- Solo se reservan espacios generales (normal o moto); los de discapacidad y embarazadas son prioritarios y no se reservan.
- Un espacio en mantenimiento no cuenta como disponible ni en la capacidad de la zona; no se puede reservar ni ocupar y el simulador no lo toca.
- No se puede poner en mantenimiento un espacio con reserva activa ni traslapar rangos.
- La alerta de voz se dice al llenarse y se repite cada 30 s mientras siga lleno (autos y motos por separado).

## Pruebas
`python3 -m pytest` (85 pruebas: lógica, base de datos, autenticación, flujo de reservas y recorrido de cada rol con Streamlit simulado).
