# Identidad del Centro de mando

El símbolo es un **mando de tres posiciones**, una por proyecto: Cerveza (amarillo), MONEYS (verde) y Transcribir
(azul). Aprobado por Nieto con la interfaz v3 y en producción desde el 11/12/2026.

- Todo sale de `generar.py` (solo necesita Pillow): `python identidad/generar.py` escribe aquí y copia a
  `app/centro/static/iconos/` lo que publica la app.
- La geometría es la del símbolo `marca` de `v3-iconos.js` (`INTERFAZ_V3.md`, Anexo C). Si cambia una, cambia la otra.
- Siempre sobre baldosa verde `#0b4a39`: el mando es blanco y no se vería en claro. A 16 px va sin la punta.
- Al cambiar el dibujo, sube el `?v=` de los iconos en `manifest.webmanifest` y en `templates/v3.html`.
- `anterior/`: la identidad de antes (la fila con interruptor), con su generador.
