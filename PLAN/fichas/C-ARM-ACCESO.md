# C-ARM-ACCESO — Pantalla de acceso y reconfirmación con huella

**Cubre:** C-ARM-ACCESO (la pantalla de entrada) y C-ARM-REAUTH (la huella que vuelve a pedirse
antes de una acción de riesgo). Comparten la misma pieza: la llave de acceso del Android.

**Qué ve y qué hace Nieto.** Al abrir la app ve un botón «Entrar con huella» (y, debajo, «Usar
contraseña»); lo toca, pone el dedo y entra; más tarde, antes de encender todos los flujos o de
lanzar algo que gasta cuota de Claude, la app le enseña qué va a hacer y le pide la huella otra vez.

**Estados que muestra.**

| Pantalla | Estado | Qué se ve |
|---|---|---|
| Acceso | Reposo | Botón «Entrar con huella»; enlace «Usar contraseña» |
| Acceso | Verificando | El diálogo de huella del Android |
| Acceso | Huella cancelada o no reconocida | «No se pudo confirmar. Prueba otra vez o usa la contraseña» |
| Acceso | Este aparato no tiene llave | Solo la contraseña, y tras entrar, «Registrar este aparato» |
| Acceso | Frenado | «Demasiados intentos. Vuelve a probar a las HH:MM» (10 por IP cada 15 min) |
| Acceso | Sesión caducada | Vuelve a Acceso con el aviso «Tu sesión ha caducado» |
| Reconfirmación | Pregunta | Ventana con **qué hace**, **el riesgo** y los botones «Confirmar con huella» / «Cancelar» |
| Reconfirmación | Ejecutando | Botón gris «Confirmando…»; después, lo que muestre la ficha de la acción |
| Reconfirmación | Permiso caducado | «Pasaron 5 minutos: confirma otra vez» |
| Reconfirmación | Huella rechazada | La acción **no se lanza**; el mensaje lo dice |

**De dónde sale el dato.** No hay dato externo: el estado sale de la tabla `usuarios` (hoy, una
fila con rol) y de la tabla `llaves` (parte pública de cada llave) de `/data/centro.db` (§ A2, § A16).
Qué acciones piden huella lo dice el campo `reconfirmar: true` del registro (§ A3), nunca la
pantalla. **Falta en el inventario:** cómo está montado el acceso del panel de MONEYS (§ A2 lo toma
como patrón: hash en `.env`, freno de 10 intentos); no hay ficha de él en `00_INVENTARIO.md`.

**Qué pasa al tocarlo, paso a paso.**

*Entrar.* (1) La pantalla pide `POST /api/acceso/desafio`. (2) El servidor devuelve un reto de un
solo uso. (3) El Android firma el reto con la llave tras la huella (WebAuthn). (4) La pantalla manda
la firma a `POST /api/acceso/verificar`. (5) El servidor comprueba la firma con la parte pública y
crea una sesión de 30 días (cookie `HttpOnly`, `Secure`, `SameSite=Strict`) [Q-A3]. (6) La app carga
la vista de procesos.

*Contraseña de respaldo.* `POST /api/acceso/contrasena`; el servidor compara con el hash de `.env` y
aplica el freno de intentos por IP. Con ella sola se registra **solo la primera llave**; las siguientes exigen una llave existente, o el código del vigía y 24 h (§ A20.6). La contraseña es generada, de 20
caracteres o más; 50 fallos al día la bloquean hasta reactivarla por SSH (§ A20.6).

*Reconfirmar.* (1) Nieto toca un botón con `reconfirmar: true`. (2) La pantalla **no** manda la
orden: pide `POST /api/reauth/desafio` con el id de la acción y sus parámetros. (3) Huella. (4) El
servidor guarda un **permiso de un solo uso**, atado a esa acción y a esos parámetros, que vale 5
minutos. (5) La pantalla manda la orden con el permiso. (6) El servidor lo comprueba y lo **gasta**
antes de ejecutar; una segunda orden igual vuelve a pedir huella. Para las rutinas y los
desbloqueos (§ A8, § A11.4), la misma pieza.

**Piezas que necesita.**
- Acceso y reconfirmación: § A2 (llave, sesión de 30 días, huella por acción de riesgo, tabla
  `usuarios`).
- Secretos: § A16 (hash de contraseña, clave de sesión en `.env`; llaves en la tabla `llaves`).
- Registro con `reconfirmar`: § A3. Despliegue y dominio: § A1.
- **Propias:** (a) ruta de alta de una llave nueva: la primera, solo con contraseña (§ A19.1); con una ya registrada
  exige la huella de una existente o un código al chat del vigía y 24 h de espera, y cada entrada con
  contraseña o llave nueva avisa por push y por ese chat (§ A20.6); el Centro corre como el usuario
  `centro` (§ A20.1); (b) tabla
  `permisos_reauth` (id, acción, hash de parámetros, caduca, usado); (c) el freno de intentos.

**Lo que existe hoy y se reutiliza.** El patrón del panel de MONEYS: hash en `.env`, `poner-contrasena.sh`
y el freno de 10 intentos por IP (§ A2, § A16; el detalle del panel no está medido aquí). Nada de
la maqueta: su PIN de 6 cifras **se descarta** (§ A2, [Q-A4]) y con él el texto «Sesión de 8 horas».

**Lo que hay que construir.**
1. Pantalla de acceso sin teclado numérico. *Hecho si:* en el Android, la huella entra en menos de 5
   s y la sesión sigue tras cerrar y abrir la app.
2. Registro y verificación de llaves WebAuthn. *Hecho si:* una llave registrada en el móvil entra; una
   firma alterada o de otro dominio es rechazada.
3. Contraseña de respaldo con freno. *Hecho si:* el intento 11 desde la misma IP en 15 min recibe
   «frenado» aun con la contraseña correcta.
4. Sesión de 30 días con cookie estricta. *Hecho si:* la cookie lleva las tres marcas y, borrada,
   la app pide entrar.
5. Reconfirmación atada a la acción. *Hecho si:* con sesión de hace una hora, «Encender todos» pide
   huella; con el permiso gastado, repetir la orden la vuelve a pedir; un permiso de otra acción es
   rechazado.
6. Cierre de sesión y lista de aparatos (revocar una llave). *Hecho si:* una llave revocada no entra.

**Seguridad y riesgo.** La huella no sale del móvil: el servidor solo guarda la parte pública. Si
falla la reconfirmación, **no se ejecuta nada** (falla cerrado). Riesgo propio: las llaves se atan al
**dominio**; si Nieto cambia el dominio de [Q-A1] después de registrarlas, hay que registrarlas de
nuevo. Por eso: **fijar el dominio antes de registrar la primera llave.** Si se pierde el móvil, la
contraseña de respaldo es la salida; revocar la llave perdida es el punto 6.

**Cómo se prueba sin tocar producción.** Servidor local en `localhost` con una base SQLite temporal
(WebAuthn funciona en `localhost`). Un autenticador virtual (el de las herramientas de Chrome) hace de
huella. *Casos de control:* sin autenticador virtual, «Entrar» falla con mensaje (si entrara, la
verificación no se aplica); acción con `reconfirmar: true` ordenada sin permiso devuelve 403. En el
móvil real, sobre el dominio nuevo aún sin datos (no hay producción que tocar).

**Depende de / bloquea a.** Depende de: la app del servidor (§ A1) y el dominio. Bloquea a: todas las
fichas (nada se ve sin sesión) y a toda acción con `reconfirmar` (C-LAN-*, interruptores, rutinas,
guía).

**Preguntas abiertas.** [Q-A3](../PREGUNTAS.md) sesión de 30 días (asumo la recomendación);
[Q-A4](../PREGUNTAS.md) huella más contraseña en vez de PIN (asumo la recomendación);
[Q-A1](../PREGUNTAS.md) dominio (atado a las llaves).

**Coste.** Construcción: 3 a 4 jornadas (estimación; WebAuthn es lo menos conocido). Recurrente:
ninguno.
