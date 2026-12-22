# 06 · Tramo 4, bloques 1 y 2: paso a paso

Pedido por Nieto el 22/12/2026: «Moneys se queda para fin de mes. Vamos a establecer un paso a paso para 1 y 2».
Hasta ahora había fichas y una lista en `03_HOJA_DE_RUTA.md`, pero no un orden de trabajo. **Es una propuesta
hasta que Nieto la dé por buena.** El detalle de cada pieza sigue en su ficha; donde choquen, manda esto.

## Tres cambios respecto a la lista de `03`

1. **Todo lo de MONEYS, al final** (pasos 7 a 9): su ciclo completo de fin de mes, las cifras y Splitwise.
2. **La cola del portátil no se construye ahora.** Era para marcas y para la puerta 2 de armonización, y Nieto ya
   aceptó que corran en la nube (Q-C4). Si alguna no puede, se recupera (`C-CMD.md`, § A19.9).
3. **«Dar formato» espera al bloque 3.** Es de Transcripciones, que no se toca hasta que Nieto repase ese proyecto.

## El orden

| Paso | Qué | Bloque | Depende de |
|---|---|---|---|
| 1 | Traer las instrucciones que solo están en el portátil | 1 | — |
| 2 | Armonización: proponer | 1 | 1 |
| 3 | Armonización: aplicar lo aceptado | 1 | 2 |
| 4 | Protocolo de marcas | 1 | 3 |
| 5 | Cambiar la foto de una pieza | 2 | 1 |
| 6 | Editar una pieza | 2 | 5 |
| 7 | Cifras de MONEYS | 2 | Fin de mes |
| 8 | Canal de consultas, con una de prueba | 1 | Fin de mes |
| 9 | Primera consulta de Splitwise | 1 | 8 |

Los pasos 5 y 6 no dependen de los 2 a 4: se pueden adelantar.

**En todos los pasos:** el código y las pruebas se hacen en la nube, en una rama. Desplegar, n8n y el servidor, desde
el portátil, con su copia previa. Crear rutinas en claude.ai y poner secretos es de Nieto. No se empieza un paso hasta
cerrar el anterior de su columna «Depende de».

## Paso 1 · Traer las instrucciones

- **Portátil:** copiar a la rama, revisados y sin secretos, los textos de marcas y de armonización
  (`CERVEZA\CERVEZAS CODE\5. PROMPTS\`) y los `SKILL.md` de sus tres tareas. No la copia de
  `Desktop\CLAUDE CODE\CERVEZAS CODE`, que no los tiene (M-12, Q-C11).
- **Portátil:** leer en n8n los campos exactos de los formularios 9A y 9C, y si 9D conserva la URL de la foto.
- **Portátil:** repasar las solicitudes atascadas de 9B (CP-01321, CP-00138, CP-01148 y CP-00567; vistas el
  09/12/2026). Retienen cualquier cambio posterior de esas piezas. **Decide Nieto** qué se hace con ellas.
- **Hecho cuando** los textos están en la rama y los campos, en `MEDICIONES.md`.

## Paso 2 · Armonización: proponer

Va primero porque no escribe en el Sheet: solo deja propuestas en Notion.

- **Nube:** el texto de la rutina en `rutinas-claude/`, como el de identificar fotos; `cerveza.armonizacion-1` pasa a
  `claude-nube`; un script para conectarla, como `poner_rutina_identificar.sh`; pruebas.
- **Nieto:** crear la rutina con los conectores de Sheets y Notion, y lanzar el script.
- **Portátil:** desplegar.
- **Hecho cuando** el botón deja propuestas nuevas en el LOG y llega el aviso. *Caso de control:* ninguna celda del
  Sheet cambia. De paso se mide el conector de Notion en una rutina, que sigue sin medir (M-34).

## Paso 3 · Armonización: aplicar lo aceptado

- **Primero, medir:** si la rutina puede escribir en una **copia** del Sheet con el conector de Sheets. Si puede, la
  clave de Cerveza no sale del portátil. Si no, va como secreto del entorno de la rutina (Q-C4), y lo pone Nieto.
- **Nube:** el texto de la rutina, con copia previa del Sheet; `cerveza.armonizacion-2` pasa a `claude-nube`; el Centro
  no la lanza a las horas en que n8n toca el Sheet, y dice a qué hora se podrá. Esa lista se revisa: la antigua no
  recoge las 00:00 y 12:00 de 9B y 9D ni las 06:00 y 08:00 del importador y RAMA LOTE.
- **Prueba real:** una sola propuesta aceptada, con Nieto delante.
- **Hecho cuando** esa propuesta pasa a `Aplicado` y existe la copia. *Caso de control:* una rechazada no cambia nada.

## Paso 4 · Protocolo de marcas

- Lo mismo que el paso 3, con `cerveza.protocolo-marcas`. Va después porque cambia más cosas: Sheet, Biblioteca y LOG.
- **Hecho cuando** hay una fila nueva en el LOG DE MARCAS con la fecha de esa pasada. *Caso de control:* un «completado»
  sin esa fila es un fallo.
- **Horario:** las tres rutinas empiezan solo con botón. Con las tres probadas, se les puede poner hora con un interruptor
  que nace apagado (P10), como la de identificar fotos.

## Paso 5 · Cambiar la foto de una pieza

- **Nube:** pantalla propia en Cerveza: código, foto y «Enviar». El servidor lo reenvía a 9C (M-27) y después lanza 9D,
  sin esperar a las 00:00 o las 12:00. Pide la huella, porque escribe en el Sheet y rehace la ficha con la API de pago que
  9D ya usaba (Q-C6).
- **Pantalla propia y no el formulario de n8n**, porque con el de n8n el Centro no sabe cuándo se ha enviado.
- **Portátil:** probar antes el reenvío contra un formulario de prueba; desplegar.
- **Prueba real:** una pieza elegida por Nieto, con su misma foto. 9D la saca y la vuelve a publicar.
- **Hecho cuando** la foto llega a la web desde el móvil. *Caso de control:* un código que no existe se rechaza y lo dice.
- «Compartir» desde la galería es del bloque 4.

## Paso 6 · Editar una pieza

- Igual que el 5, con 9A y 9B. La pantalla enseña lo que hay hoy en el Sheet y deja cambiar solo los campos de 9A.
- **Hecho cuando** un campo cambia en el Sheet sin esperar a medianoche. *Caso de control:* una pieza con una solicitud
  atascada avisa, en vez de decir «guardado».
- Al cerrar, 9B y 9D dejan de ser botones sueltos.

## Pasos 7 a 9 · Con MONEYS, desde fin de mes

Después del ciclo completo de MONEYS de Nieto, y sin ninguna ejecución real de MONEYS sin su orden (§ A24.9).

- **7. Cifras:** tesorería y último cierre. MONEYS da un acceso de solo lectura a `/api/moneys` (Q-M8), que en noviembre
  respondía 503 a propósito: se comprueba antes. Las cifras no se guardan. *Caso de control:* coinciden con el panel a la
  misma hora.
- **8. Canal de consultas:** pantalla «Preguntar» con una consulta inventada. *Caso de control:* la cifra inventada no
  aparece en ningún sitio del servidor (P15).
- **9. Splitwise:** una consulta de solo lectura. **Nieto dice cuál quiere primero.** El mismo control, con un importe real.

## Lo que se queda fuera de estos bloques

| Qué | Cuándo |
|---|---|
| Dar formato a lo transcrito | Bloque 3, tras el repaso de Nieto |
| Cola del portátil | Solo si una rutina no puede correr en la nube; si no, bloque 5 |
| «Compartir» una foto desde la galería | Bloque 4 |
