# Guía de las tareas de Nieto — Centro de mando

21/11/2026. Lo que solo puedes hacer tú para que el Centro de mando pueda empezar a construirse,
paso a paso y en orden. Cada tarea dice **por qué**, **cuánto tarda**, **cómo sabes que salió bien** y
**qué me pasas** después. La lista de seguimiento, con casillas, está en el artifact
«Tareas de Nieto», https://claude.ai/artifact/ENDp4V9KGa4Kf4vRRJBxRL; los números **T1…T13** son los mismos.

**Regla para toda la guía:** ninguna clave, token ni contraseña se pega en un chat ni se guarda en un
archivo del proyecto. Van a tu gestor de contraseñas y, cuando un script la pida, se escribe ahí (no
se ve al escribir).

**Estado al 25/11/2026, tras tus respuestas** (`PLAN/PREGUNTAS.md`, § A23 de la arquitectura):

| Tarea | Estado |
|---|---|
| T1 Hoja de respuestas | **Hecha** |
| T2 Repositorio de Cerveza | **Hecha**: es privado (Q-C10) |
| T3 Exportar la fase IV | **Ya no hace falta**: existe, pero queda fuera del Centro (decisión del 26/11) |
| T4 Parar el `python3` | **Hecha** el 26/11 (M-22) |
| T5 Cerrar el 5678 | **En suspenso** (Q-A7: no por ahora). Ya no bloquea H0. Se vuelve a preguntar antes de publicar el puente |
| T6 Dominio | **Hecha** el 26/11: `central-juvufu.duckdns.org` → 130.61.37.251 |
| T7 Clave de n8n | **Hecha** el 26/11: clave propia «CENTRO DE MANDO», con ámbitos Custom (M-23) |
| T8 Flujos de prueba | **Hecha** el 26/11: los cinco `CM · PRUEBA*` importados |
| T9 Pruebas de H0 | **Hecha** el 26/11: todo pasa (M-23 a M-30) |
| T10 Rutina de prueba (H2) | **Hecha** el 01/12: lanza, lee Drive y avisa en 29 s, con la red del entorno abierta a los dos dominios (M-31 a M-34) |
| T12 Cuenta lectora | **Ya no hace falta**: se reutilizan las existentes (Q-M7) |
| T13 Vigía externo | **Ya no hace falta**: aceptas el hueco (Q-A9) |

---

## Bloque 1 · Sin tocar nada (cuando quieras, unos 30 min)

### T1 · Contestar la hoja de respuestas · 20 min
- **Por qué:** 42 preguntas del plan; casi todas tienen ya mi recomendación marcada.
- **Cómo:** abre https://claude.ai/artifact/4yfe9rHTMJ3fMu552viPXX. Toca la opción de cada una o usa
  «Aceptar mis recomendaciones en las pendientes» y contesta tú las 8 sin recomendación.
- **Hecho cuando:** el contador dice «39 de 39 contestadas».
- **Qué me pasas:** nada; dime «hoja contestada» y las aplico.

### T2 · Ver si el repositorio de Cerveza es privado · 2 min
- **Por qué:** está en GitHub y contiene el `X-Auth-Token` del conversor a PDF escrito a mano (Q-C10).
- **Cómo:** en GitHub, abre el repositorio `CERVEZAS` de tu cuenta. Al lado del nombre pone
  **Private** o **Public**.
- **Si es público:** hay que rotar ese token cuanto antes (trabajo de Cerveza, aparte de este plan).
- **Qué me pasas:** «privado» o «público» (en la hoja, Q-C10).

### T3 · Exportar la fase IV de MONEYS · 2 min
- **Por qué:** el Lanzador la llama y no tenemos su JSON (Q-M2).
- **Cómo:** en n8n, abre «MONEYS - FASE IV_Report» → menú ⋯ → **Download**. Guárdalo en
  `CENTRO DE MANDO\JSON N8N MONEYS\` (esa carpeta está fuera de git).
- **Hecho cuando:** el archivo está en esa carpeta.

---

## Bloque 2 · Servidor (un rato tranquilo, unos 30 min; mejor con el portátil)

Puedes hacerlo tú en una terminal, o decirme «hazlo» con tu aprobación expresa, y lo hago yo con
estas mismas órdenes. Las órdenes del servidor se escriben después de entrar con:

```powershell
& "C:\Program Files\Git\bin\bash.exe" "C:/Users/aleja/Claude/Projects/SERVIDOR ORACLE/conectar.sh"
```

### T4 · Parar el `python3` colgado (si decides que sí, Q-A5) · 3 min
- **Por qué:** lleva 37 días ocupando una CPU entera y 3,9 GB de memoria. Es un diagnóstico de un
  agente que se quedó colgado; no es de ninguna app.
- **Órdenes (en el servidor):**
  1. Guardar qué era, por si acaso:
     `ps -o pid,lstart,etime,args -p 1047593 > ~/python-colgado-$(date +%F).txt`
  2. Pararlo: `kill 1047593`
  3. Comprobarlo: `ps -p 1047593 || echo parado`. Si sigue vivo tras 10 segundos: `kill -9 1047593`.
- **Hecho cuando:** `ps` ya no lo enseña, y en unos minutos `uptime` baja la carga de 1,00 y
  `free -h` sube la memoria disponible unos 4 GB.

### T5 · Cerrar el puerto 5678 a internet (Q-A7) · 15 min
- **Por qué:** n8n responde por ese puerto sin HTTPS, saltándose nginx. Medido (M-02): Docker lo
  publica por su cuenta, así que la regla del cortafuegos que parece abrirlo no importa; se cierra en
  la cadena `DOCKER-USER`. Va **antes** de crear la clave de n8n y el puente.
- **No afecta a:** `juvufu.duckdns.org` (pasa por nginx), los webhooks, ni a nada que llame a n8n desde
  el propio servidor. Solo corta el acceso directo `IP:5678` desde fuera.
- **Pasos:**
  1. **Antes**, desde el portátil, en PowerShell (si responde, está abierto):
     ```powershell
     curl.exe -s -m 6 http://130.61.37.251:5678/healthz
     ```
  2. **Copia** de las reglas actuales (en el servidor):
     `sudo sh -c 'iptables-save > /root/iptables.bak-$(date +%Y%m%d-%H%M)'`
  3. **La regla** (verificada sin aplicar, M-21):
     `sudo iptables -I DOCKER-USER -i enp0s6 -p tcp -m conntrack --ctorigdstport 5678 --ctdir ORIGINAL -j DROP`
  4. **Que sobreviva a un reinicio.** Docker crea esa cadena al arrancar, así que no vale el archivo
     de reglas: va una unidad de systemd. Crear `/etc/systemd/system/cierre-5678.service` con
     `sudo nano /etc/systemd/system/cierre-5678.service` y este contenido:
     ```ini
     [Unit]
     Description=Cierra el 5678 de n8n a internet (cadena DOCKER-USER)
     After=docker.service
     Requires=docker.service

     [Service]
     Type=oneshot
     RemainAfterExit=yes
     ExecStart=/bin/sh -c 'iptables -C DOCKER-USER -i enp0s6 -p tcp -m conntrack --ctorigdstport 5678 --ctdir ORIGINAL -j DROP 2>/dev/null || iptables -I DOCKER-USER -i enp0s6 -p tcp -m conntrack --ctorigdstport 5678 --ctdir ORIGINAL -j DROP'

     [Install]
     WantedBy=multi-user.target
     ```
     Y después: `sudo systemctl daemon-reload && sudo systemctl enable --now cierre-5678.service`
  5. **Comprobar:**
     - en el servidor: `curl -s http://127.0.0.1:5678/healthz` → `{"status":"ok"}`;
     - desde el portátil, la orden del paso 1 ahora **no responde** (se agota a los 6 s);
     - desde el portátil, n8n por su dominio sigue vivo:
       ```powershell
       curl.exe -s https://juvufu.duckdns.org/healthz
       ```
- **Vuelta atrás** (si algo de n8n dejara de funcionar):
  `sudo iptables -D DOCKER-USER -i enp0s6 -p tcp -m conntrack --ctorigdstport 5678 --ctdir ORIGINAL -j DROP && sudo systemctl disable --now cierre-5678.service`
- **Opcional:** en la consola de Oracle, la lista de seguridad de la subred tiene seguramente una regla
  de entrada para el 5678; puedes quitarla también.
- **Qué me pasas:** «5678 cerrado». Yo actualizo `SERVIDOR ORACLE\LEEME.md` y la auditoría, que es
  donde se corrige lo del servidor.

### T6 · Crear el dominio de DuckDNS (Q-A1) · 5 min
- **Por qué:** el Centro tiene su propio dominio. Va antes de registrar ninguna llave de acceso, que
  queda atada al dominio.
- **Cómo:** entra en duckdns.org con tu cuenta, escribe `central-juvufu` en «sub
  domain», **add domain**, pon `130.61.37.251` en «current ip» y **update ip**.
- **Hecho cuando**, en PowerShell, esto devuelve `130.61.37.251`:
  ```powershell
  Resolve-DnsName central-juvufu.duckdns.org
  ```

---

## Bloque 3 · n8n: el hito H0 (unos 45 min)

### T7 · Crear la clave de la API de n8n (Q-N4) · 5 min
- **Hecha el 26/11: clave propia «CENTRO DE MANDO»** (§ A23.3). No se comparte: lo de MONEYS era
  un token MCP, que es otra cosa.
- **Cómo:** n8n → **Settings** → **n8n API** → **Create an API key**. Nombre: `centro-de-mando`.
  Caducidad: 90 días (para H0; la de producción se crea al desplegar).
- **Ámbitos (scopes)** que hay que marcar, y ninguno más:
  - de **flujos** (workflow): listar, leer, publicar y despublicar (`list`, `read`, `activate`,
    `deactivate`);
  - de **ejecuciones** (execution): listar y leer (`list`, `read`).

  Crear y borrar flujos **no** hace falta: con ámbitos, la prueba `ambitos` de T9 sobra y se salta.
- **Guárdala** en tu gestor de contraseñas. Se ve una sola vez. No la pegues en ningún chat: `h0.sh`
  te la pide sin mostrarla.

### T8 · Importar los cinco flujos de prueba · 15 min
- **Por qué:** H0 se prueba con flujos nuevos, nunca con los de producción.
- **Dónde:** `CENTRO DE MANDO\H0\flujos\`. Están validados y no llevan ninguna credencial.
- **Cómo:** en n8n, **Create workflow** → menú ⋯ → **Import from File**, uno por uno, **en este
  orden**, y **Save** cada uno **sin publicarlo**:
  1. `CM-PRUEBA-SUB.json`
  2. `CM-PRUEBA-ERR.json`
  3. `CM-PRUEBA.json`: en el nodo «Llamar a CM · PRUEBA-SUB», elige **CM · PRUEBA-SUB** en la lista.
  4. `CM-PRUEBA-FORM.json`: abre el nodo del formulario y copia su **Production URL**.
  5. `CM-PRUEBA-ECO.json`
  6. Vuelve a **CM · PRUEBA-SUB** → ⚙ **Settings** → **Error workflow** → **CM · PRUEBA-ERR** → Save.
- **Apunta** el id de cada uno: es el trozo de la URL tras `/workflow/`.
- **Hecho cuando:** los cinco están guardados y **ninguno está publicado**.

### T9 · Lanzar las comprobaciones de H0 · 15 min
- **Cómo:** en PowerShell, de una en una. Cada una pide la clave, sin mostrarla:
  ```powershell
  & "C:\Program Files\Git\bin\bash.exe" "C:/Users/aleja/Claude/Projects/CENTRO DE MANDO/H0/h0.sh" lecturas
  ```
  ```powershell
  & "C:\Program Files\Git\bin\bash.exe" "C:/Users/aleja/Claude/Projects/CENTRO DE MANDO/H0/h0.sh" ambitos
  ```
  (Esta segunda **se salta** si la clave tiene ámbitos: ya sabemos que es limitada.)
  ```powershell
  & "C:\Program Files\Git\bin\bash.exe" "C:/Users/aleja/Claude/Projects/CENTRO DE MANDO/H0/h0.sh" pruebas
  ```
- `lecturas` solo lee. `ambitos` crea un flujo vacío y lo borra al momento. `pruebas` publica, ejecuta
  y **despublica** solo los flujos de prueba, y te pide sus ids y la URL del formulario. Las dos que
  escriben te piden confirmación escribiendo `SI`.
- **Hecho cuando:** hay tres archivos en `H0\resultados\`.
- **Qué me pasas:** «H0 hecho». Leo esos archivos, los llevo a `MEDICIONES.md` y corrijo el plan
  donde dependía de ellos.

---

## Bloque 4 · Claude: el hito H2 (unos 30 min)

### T10 · La rutina de prueba de Claude · 30 min
- **Por qué:** comprobar si una rutina en la nube puede hacer la identificación de PDT LISTAR: si tiene
  el conector de Drive, cuánto tarda en arrancar y si puede avisar al terminar.
- **Pasos:**
  1. **En Drive**, crea una carpeta `CM PRUEBA H2` y **copia** dentro 3 a 5 fotos cualquiera. **Nunca**
     uses PDT LISTAR: la prueba escribe un archivo en la carpeta.
  2. (Ya no hace falta publicar CM · PRUEBA-ECO a mano: lo hace el script del paso 4.)
  3. **En claude.ai/code/routines**, crea una rutina «CM · prueba H2»:
     - disparador: **API** (copia la URL y el token que te da: el token se ve una vez);
     - conectores: **Google Drive** y **Notion** (si no aparecen, ese ya es el resultado: apúntalo);
     - acceso a internet permitido hacia `juvufu.duckdns.org`;
     - instrucciones:
       > Lista las imágenes de la carpeta de Google Drive «CM PRUEBA H2» y cuéntalas. Escribe en esa
       > misma carpeta un archivo `_prueba_h2.txt` con el número de imágenes y la hora. Después haz una
       > petición POST a `https://juvufu.duckdns.org/webhook/cm-prueba-eco-542b661c479c` con el cuerpo
       > JSON `{"lanzamiento_id": "<el texto que recibiste al lanzarte>", "imagenes": <número>}`. Si
       > algo falla, manda el mismo POST con `"error": "<qué falló>"`.
  4. **Lánzala con el script** (`h0.sh h2`): te pide el id de CM · PRUEBA-ECO (`smj8eSHplUin9GQG`),
     la URL de la API de la rutina, la cabecera `anthropic-beta` del ejemplo de claude.ai, `SI`, la
     clave de n8n y el token de la rutina (estos dos no se ven). Publica CM · PRUEBA-ECO, lanza la
     rutina con el texto `lanzamiento_id=prueba-h2-1`, espera el aviso hasta 30 minutos y despublica
     CM · PRUEBA-ECO al final.
- **Hecho cuando:** el script dice «LLEGÓ», y en la carpeta está `_prueba_h2.txt` con el número
  correcto.
- **Fíjate y apúntalo:** si salieron los conectores, cuánto tardó de principio a fin, y si la rutina
  pidió algún permiso.

---

### T14 · Conectar la rutina «CM · Identificar fotos» · 15 min
- **Por qué:** es el paso de «la playa» que hoy obliga a abrir Claude a mano.
- **Antes:** la versión nueva, desplegada (`bash despliegue/desplegar.sh`).
- **Pasos:**
  1. En **claude.ai/code/routines**, crea la rutina `CM · Identificar fotos`:
     - instrucciones: el texto de `rutinas-claude/identificar-lote-cerveza.md`, desde debajo de la línea
       `---8<---` hasta el final;
     - conectores: deja solo **Google Drive**;
     - entorno: uno nuevo, `CM identificar`, con la red en **Limited**, el dominio
       `central-juvufu.duckdns.org` en **Allowed domains** y marcada la casilla de los gestores de paquetes;
     - disparador: **API**. Te da una URL y un token, que se ve una sola vez.
  2. Lanza `bash despliegue/poner_rutina.sh identificar`. Te deja en el portapapeles la línea que hay que pegar en
     las **Environment variables** de ese entorno. La URL y el token los lee de
     `rutinas-claude/TOKEN RUTINA IDENTIFICACIÓN..txt` (fuera de git); si no está, los pide.
  3. Al final ofrece probarla con la carpeta `CM PRUEBA H2` (tres JPEG y un HEIC). No toca PDT LISTAR.
- **Hecho cuando:** dice «completado · 4 fotos». Para repetir solo la prueba, el mismo script con `probar`.

### T10 bis · Conectar la rutina «CM · Proponer marcas» · 10 min
- **Antes:** la versión con el botón «Pedir candidatos», desplegada.
- **Pasos:**
  1. En **claude.ai/code/routines**, crea la rutina `CM · Proponer marcas`: el texto de
     `rutinas-claude/proponer-marcas.md`, desde debajo de `---8<---`; conectores, solo **Notion** y **Google Drive**; el
     entorno **CERVEZAS JUVUFU NUBE**; disparador, **API**. Copia la URL y el token: el token se ve una sola vez.
  2. Lanza `bash despliegue/poner_rutina.sh marcas` y sigue lo que dice. La prueba no escribe en Notion.
- **Hecho cuando:** la prueba dice «completado» y «PRUEBA · », con los candidatos.

---

## Bloque 5 · Más adelante (antes de los hitos 4, 5 y 8)

### T11 · Notion: la vista de «Pendiente» y una integración de lectura (Q-T2) · 10 min
- **Vista:** en la base «Cola de tareas» → **+** (nueva vista) → Tabla → nombre `Pendiente` → filtro
  **Estado es Pendiente**. Copia su enlace (⋯ → Copy link to view).
- **Integración:** notion.so/profile/integrations → **New integration** → interna, nombre «Centro de
  mando (lectura)», capacidades: **solo Read content**. Guarda su token en el gestor. Después, en «Cola
  de tareas» → ⋯ → **Connections** → añade esa integración (solo a esa base).
- **Qué me pasas:** el enlace de la vista (no es secreto).

### T12 · Cuenta de servicio de solo lectura para los Sheets (Q-M7) · 15 min
- **Cómo:** Google Cloud Console → el proyecto que ya usas para MONEYS → **IAM y administración** →
  **Cuentas de servicio** → **Crear**, nombre `centro-lectura`, **sin ningún rol**. En la cuenta →
  **Claves** → **Agregar clave** → JSON. Guarda el archivo **junto a las otras credenciales**, fuera de
  cualquier repositorio (la carpeta de Dropbox `N8N CLOUD - RESCATE`).
- **Comparte** el Sheet «MONEYS 2026» y el Sheet maestro «CERVEZAS» con el correo de esa cuenta,
  como **Lector**.
- **Qué me pasas:** el correo de la cuenta (no es secreto) y dónde dejaste el archivo. Yo lo apunto en
  `CLAVES-Y-SECRETOS.md`.

### T13 · Decidir el vigía externo (Q-A9) · 10 min (si contestas que sí)
- Darte de alta en un servicio gratuito de «hombre muerto» que te avise por correo si el Centro deja
  de mandar su latido. Se elige el servicio cuando el Centro exista; hoy solo hace falta la decisión.
