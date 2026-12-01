# Plan de la noche — hito 1 desplegado (02→03/12/2026)

**Objetivo:** que por la mañana `https://central-juvufu.duckdns.org` abra la app con la contraseña de
Nieto y enseñe el estado real de los procesos, leído de n8n, **sin lanzar ni apagar nada** (hito 1,
`PLAN/03_HOJA_DE_RUTA.md`). Lo hace Claude solo, de noche, tras la autorización de Nieto en el chat.

## Antes de irse a dormir: lo que hace Nieto (≈ 15 min)

| # | Qué | Cómo | Por qué no lo puede hacer Claude |
|---|---|---|---|
| N1 | Poner los dos secretos en el servidor | Git Bash: `bash despliegue/poner_secretos.sh` (contraseña ×2 y clave de n8n; no se ven). Debe acabar con **OK** en 2) y 3) | Regla 4: Claude no ve ni la contraseña ni la clave |
| N2 | Crear un repositorio **privado y vacío** en GitHub, por ejemplo `Juvufu-24/CENTRO-DE-MANDO`, sin README | github.com → New repository | Crear repositorios es de Nieto. La regla 3 pide desplegar un commit ya subido |
| N3 | Autorizar en el chat, en una frase, las acciones de la noche (abajo, «Lo que toca la noche») y el push a ese repositorio | Escribirlo en el chat | Sin su autorización expresa, Claude no toca el servidor ni sube nada |
| N4 | Dejar el PC encendido, enchufado y con esta sesión abierta | — | La noche corre en esta sesión |

## Lo que toca la noche (y lo que no)

**Toca, en el servidor:**
- crea los usuarios de sistema `centro` y `centro-n8n` (sin shell, sin `sudo` ni Docker);
- crea `/opt/centro` (el código de un commit subido, con su venv) y `/data/centro` (la base);
- instala tres servicios propios de systemd: `centro-web` (gunicorn en `127.0.0.1:8030`),
  `centro-tareas` y `centro-n8n` (`127.0.0.1:8031`);
- añade **un bloque nuevo de nginx**, `central-juvufu`, y le pone el certificado con certbot. Para eso
  hay que **recargar nginx**, y la recarga pasa por los bloques de las otras cuatro apps. Antes se
  guarda una copia de `/etc/nginx` y se comprueba con `nginx -t`.

**No toca:** n8n (ni el contenedor ni ningún flujo: el Centro solo **lee** su API), los bloques de
nginx de las otras apps, el cortafuegos, la web de la colección, el panel MONEYS, Splitwise, el
Sheet, Drive ni Notion.

## Fases

| Fase | Qué | Hecho cuando (caso de control) |
|---|---|---|
| F1 · Código | En la rama: (a) **modo solo lectura**: con `CENTRO_SOLO_LECTURA=1`, `centro-n8n` rechaza toda llamada que no sea de lectura, y la web no ofrece interruptores, lanzar, rutinas ni Enviar; (b) dominio `central-juvufu` (llave y origen); (c) registro al día con H0 y § A24 (versión publicada leída de `activeVersionId`, sub-flujos, Lanzador v2 y ACTUALIZAR, fase IV fuera, `CM · PRUEBA` como flujo de control); (d) sondas reales: n8n, colección, MONEYS `/salud` | Suite en verde, más tests nuevos: con solo lectura, un `POST` de encender o lanzar → 403, y `centro-n8n` no llega a hacer la llamada |
| F2 · Kit | `despliegue/`: unidades de systemd, bloque de nginx, `instalar.sh` (idempotente) y `deshacer.sh` | `bash -n`, `nginx -t` en el servidor antes de recargar |
| F3 · Subir | Merge de `main` en la rama, y push de las dos al repositorio privado | El commit que se despliega está en GitHub |
| F4 · Reconocimiento | Solo lectura: `comprobar_servidor.sh`, puertos 8030 y 8031 libres, `nginx -t`, `certbot certificates`, Python, disco y memoria | Todo en verde; si no, **se para** y se cuenta |
| F5 · Instalar | Copia de `/etc/nginx` → usuarios, carpetas, código (`git archive` del commit subido), venv, servicios | Los tres servicios `active`; `curl 127.0.0.1:8030/salud` → 200; `centro-n8n` lee n8n (200) |
| F6 · Publicar | Bloque de nginx, `nginx -t`, recarga, certbot para `central-juvufu`, `nginx -t`, recarga | `https://central-juvufu.duckdns.org/salud` → 200 **desde fuera**; `http` → 301; y **las otras apps siguen respondiendo desde fuera**: colección 302, n8n 200, MONEYS `/salud` 200 |
| F7 · Comprobar | Contraseña equivocada → rechazada; la tabla de procesos con datos reales y comparada con el listado de n8n; con solo lectura, encender un flujo → 403; cabeceras de seguridad; los servicios arrancan solos (`enabled`) | Cada punto con su salida en `MEDICIONES.md` |
| F8 · Contar | `despliegue/DESPLIEGUE.md` (lo hecho, cómo deshacerlo); `MEDICIONES.md`; el informe de la mañana | Nieto lo tiene al despertar |

## Reglas de parada (nunca se improvisa de noche)

- Si **`nginx -t` falla**, no se recarga: se deshace el bloque nuevo y se para.
- Si, tras una recarga, **alguna de las otras apps deja de responder** desde fuera, se vuelve en el
  acto a la copia de `/etc/nginx`, se recarga y se para.
- Si **certbot falla**, el Centro se queda sin publicar (servicios parados, sin bloque de nginx) y se
  cuenta por la mañana. Nada a medias en nginx.
- Si algo pide una decisión que no está en este plan, **no se decide**: se deja anotado y se sigue con
  lo que no dependa de ello.
- Nunca: tocar n8n, `docker`, el cortafuegos, otra app o un secreto; abrir `/etc/centro/*.env`.

## Por la mañana: lo que hace Nieto (≈ 5 min)

1. Entrar desde el Android en `https://central-juvufu.duckdns.org` con la contraseña y **registrar la
   llave** (la huella) cuando la app lo ofrezca.
2. Caso de control del hito 1: publicar `CM · PRUEBA` en n8n y ver que la tabla del Centro cambia en
   menos de 2 minutos; luego despublicarlo.

## Riesgos que quedan

- Que el clasificador de permisos de esta sesión pare una orden de la noche (por ejemplo, un `sudo` en
  el servidor). Si pasa, Claude no la salta: la deja anotada y sigue con lo que no dependa de ella. Qué
  modo de permisos usa la sesión lo decide Nieto.
- Horarios del registro que son hipótesis (desviación 5 de `CONSTRUCCION.md`): un flujo podría salir
  «Sin señal» sin estarlo. En el hito 1 no suena nada (los avisos son del hito 2), y se corrige con lo
  que se vea.
