// AVISO (09/12/2026): este archivo es la versión de la acción `centro.prueba`. La acción `moneys.csv`
// (nodos «Huella del archivo», «Entradas · CSV», «Ejecutar Lanzador MONEYS v2» y los cambios en «Validar orden»
// y «Evento final») se hizo con update_workflow y está descrita en n8n/LANZADOR_ENTRADA_CENTRO.md. Para
// reconstruir el puente, parte del flujo de n8n, no de aquí.
import { workflow, node, trigger, sticky, newCredential, ifElse, switchCase, expr } from '@n8n/workflow-sdk';

const entrada = trigger({
  type: 'n8n-nodes-base.webhook',
  version: 2.1,
  config: {
    name: 'Orden del Centro',
    parameters: {
      httpMethod: 'POST',
      path: 'centro-mando',
      authentication: 'headerAuth',
      responseMode: 'responseNode',
      options: {}
    },
    credentials: { httpHeaderAuth: newCredential('CM · PUENTE') },
    position: [0, 300]
  },
  output: [{ body: { accion: 'centro.prueba', parametros: { falla: 'no' }, lanzamiento_id: 'AbCdEfGhIjKlMnOpQrStUv' } }]
});

const validar = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Validar orden',
    parameters: {
      mode: 'runOnceForAllItems',
      language: 'javaScript',
      jsCode:
        "// Catálogo cerrado del puente (§ A6.1). Una acción que no esté aquí no se ejecuta nunca.\n" +
        "const CATALOGO = {\n" +
        "  'centro.prueba': { proceso: 'centro.cm-prueba-sub', proyecto: 'centro', parametros: { falla: ['no', 'si'] } },\n" +
        "};\n" +
        "const b = $input.first().json.body || {};\n" +
        "const accion = b.accion, params = b.parametros ?? {}, lid = b.lanzamiento_id;\n" +
        "const c = CATALOGO[accion];\n" +
        "let motivo = null;\n" +
        "if (typeof lid !== 'string' || !/^[A-Za-z0-9_-]{16,64}$/.test(lid)) motivo = 'lanzamiento_id no válido';\n" +
        "else if (!c) motivo = 'acción fuera del catálogo';\n" +
        "else if (typeof params !== 'object' || params === null || Array.isArray(params)) motivo = 'parametros no válidos';\n" +
        "else {\n" +
        "  for (const k of Object.keys(params)) if (!(k in c.parametros)) motivo = 'parámetro no declarado: ' + k;\n" +
        "  for (const [k, vals] of Object.entries(c.parametros)) if (!vals.includes(params[k])) motivo = 'parámetro fuera de su lista: ' + k;\n" +
        "}\n" +
        "return [{ json: { valido: motivo === null, motivo, accion, parametros: params, parametros_json: JSON.stringify(params),\n" +
        "  lanzamiento_id: lid, proceso: c ? c.proceso : null, proyecto: c ? c.proyecto : null } }];\n"
    },
    position: [220, 300]
  },
  output: [{ valido: true, motivo: null, accion: 'centro.prueba', parametros: { falla: 'no' }, parametros_json: '{"falla":"no"}', lanzamiento_id: 'AbCdEfGhIjKlMnOpQrStUv', proceso: 'centro.cm-prueba-sub', proyecto: 'centro' }]
});

const esValida = ifElse({
  version: 2.2,
  config: {
    name: '¿Orden válida?',
    parameters: {
      conditions: {
        options: { caseSensitive: true, leftValue: '', typeValidation: 'strict' },
        conditions: [{ leftValue: expr('{{ $json.valido }}'), operator: { type: 'boolean', operation: 'true', singleValue: true }, rightValue: '' }],
        combinator: 'and'
      }
    },
    position: [440, 300]
  }
});

const rechazar = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: {
    name: 'Responder 400',
    parameters: {
      respondWith: 'json',
      responseBody: expr('{{ { aceptado: false, motivo: $json.motivo } }}'),
      options: { responseCode: 400 }
    },
    position: [660, 460]
  }
});

const aceptar = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: {
    name: 'Responder 202',
    parameters: {
      respondWith: 'json',
      responseBody: expr('{{ { aceptado: true, accion: $json.accion, ejecucion_puente: $execution.id } }}'),
      options: { responseCode: 202 }
    },
    position: [660, 200]
  }
});

const verificar = node({
  type: 'n8n-nodes-base.httpRequest',
  version: 4.4,
  config: {
    name: 'Preguntar al Centro',
    parameters: {
      method: 'GET',
      url: expr("https://central-juvufu.duckdns.org/api/lanzamientos/{{ $('Validar orden').item.json.lanzamiento_id }}/verificar"),
      authentication: 'genericCredentialType',
      genericAuthType: 'httpHeaderAuth',
      sendQuery: true,
      specifyQuery: 'keypair',
      queryParameters: {
        parameters: [
          { name: 'accion', value: expr("{{ $('Validar orden').item.json.accion }}") },
          { name: 'parametros', value: expr("{{ $('Validar orden').item.json.parametros_json }}") }
        ]
      },
      options: { response: { response: { neverError: true, responseFormat: 'json' } }, timeout: 15000 }
    },
    credentials: { httpHeaderAuth: newCredential('CM · PUENTE') },
    position: [880, 200]
  },
  output: [{ valido: true }]
});

const esVerificada = ifElse({
  version: 2.2,
  config: {
    name: '¿Lo emitió el Centro?',
    parameters: {
      conditions: {
        options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' },
        conditions: [{ leftValue: expr('{{ $json.valido === true }}'), operator: { type: 'boolean', operation: 'true', singleValue: true }, rightValue: '' }],
        combinator: 'and'
      }
    },
    position: [1100, 200]
  }
});

const eventoIniciado = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Evento iniciado',
    parameters: {
      mode: 'runOnceForAllItems',
      language: 'javaScript',
      jsCode:
        "const v = $('Validar orden').first().json;\n" +
        "return [{ json: { proceso: v.proceso, proyecto: v.proyecto, estado: 'iniciado',\n" +
        "  id_evento: 'puente:' + $execution.id + ':iniciado', ocurrido_en: new Date().toISOString(), origen: 'centro',\n" +
        "  lanzamiento_id: v.lanzamiento_id, ejecucion_id: String($execution.id),\n" +
        "  execution_url: 'https://juvufu.duckdns.org/workflow/' + $workflow.id + '/executions/' + $execution.id } }];\n"
    },
    position: [1320, 120]
  },
  output: [{ proceso: 'centro.cm-prueba-sub', proyecto: 'centro', estado: 'iniciado', id_evento: 'puente:1:iniciado', ocurrido_en: '2026-12-09T10:00:00.000Z', origen: 'centro', lanzamiento_id: 'AbCdEfGhIjKlMnOpQrStUv', ejecucion_id: '1', execution_url: 'https://juvufu.duckdns.org/workflow/x/executions/1' }]
});

const avisarIniciado = node({
  type: 'n8n-nodes-base.httpRequest',
  version: 4.4,
  config: {
    name: 'Avisar: iniciado',
    onError: 'continueRegularOutput',
    parameters: {
      method: 'POST',
      url: 'https://central-juvufu.duckdns.org/api/eventos',
      authentication: 'genericCredentialType',
      genericAuthType: 'httpHeaderAuth',
      sendBody: true,
      contentType: 'json',
      specifyBody: 'json',
      jsonBody: expr('{{ JSON.stringify($json) }}'),
      options: { timeout: 15000 }
    },
    credentials: { httpHeaderAuth: newCredential('CM · PUENTE') },
    position: [1540, 120]
  },
  output: [{ ok: true, duplicado: false }]
});

const porAccion = switchCase({
  version: 3.2,
  config: {
    name: 'Según la acción',
    parameters: {
      rules: {
        values: [
          {
            outputKey: 'centro.prueba',
            renameOutput: true,
            conditions: {
              options: { caseSensitive: true, leftValue: '', typeValidation: 'strict' },
              conditions: [{ leftValue: expr("{{ $('Validar orden').first().json.accion }}"), operator: { type: 'string', operation: 'equals' }, rightValue: 'centro.prueba' }],
              combinator: 'and'
            }
          }
        ]
      },
      options: {}
    },
    position: [1760, 120]
  }
});

const entradasPrueba = node({
  type: 'n8n-nodes-base.set',
  version: 3.4,
  config: {
    name: 'Entradas · prueba',
    parameters: {
      mode: 'manual',
      includeOtherFields: false,
      assignments: {
        assignments: [
          { id: 'falla', name: 'falla', value: expr("{{ $('Validar orden').first().json.parametros.falla }}"), type: 'string' }
        ]
      },
      options: {}
    },
    position: [1980, 120]
  },
  output: [{ falla: 'no' }]
});

const ejecutarPrueba = node({
  type: 'n8n-nodes-base.executeWorkflow',
  version: 1.2,
  config: {
    name: 'Ejecutar CM · PRUEBA-SUB',
    onError: 'continueErrorOutput',
    parameters: {
      source: 'database',
      workflowId: { __rl: true, mode: 'id', value: 'bIeL6elxKakGX6ah', cachedResultName: 'CM · PRUEBA-SUB' },
      workflowInputs: { mappingMode: 'defineBelow', value: {}, matchingColumns: [], schema: [], attemptToConvertTypes: false, convertFieldsToString: true },
      options: { waitForSubWorkflow: true }
    },
    position: [2200, 120]
  },
  output: [{ eco: 'sub-ok', hora: '2026-12-09T10:00:00.000Z' }]
});

const eventoFinal = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Evento final',
    parameters: {
      mode: 'runOnceForAllItems',
      language: 'javaScript',
      jsCode:
        "// Contrato de las fases (§ A24.4): {estado, procesados, resumen}. Si el destino no lo da, «completado».\n" +
        "const v = $('Validar orden').first().json;\n" +
        "const r = $input.first().json || {};\n" +
        "const VALIDOS = ['completado', 'sin_pendientes', 'parcial', 'fallido'];\n" +
        "const estado = VALIDOS.includes(r.estado) ? r.estado : 'completado';\n" +
        "const procesados = Number.isInteger(r.procesados) && r.procesados >= 0 ? r.procesados : null;\n" +
        "const resumen = typeof r.resumen === 'string' ? r.resumen.slice(0, 1500) : null;\n" +
        "const ini = new Date($('Evento iniciado').first().json.ocurrido_en);\n" +
        "return [{ json: { proceso: v.proceso, proyecto: v.proyecto, estado, procesados, resumen,\n" +
        "  id_evento: 'puente:' + $execution.id + ':final', ocurrido_en: new Date().toISOString(), origen: 'centro',\n" +
        "  duracion_segundos: Math.max(0, Math.round((Date.now() - ini.getTime()) / 1000)),\n" +
        "  lanzamiento_id: v.lanzamiento_id, ejecucion_id: String($execution.id),\n" +
        "  execution_url: 'https://juvufu.duckdns.org/workflow/' + $workflow.id + '/executions/' + $execution.id } }];\n"
    },
    position: [2420, 40]
  },
  output: [{ proceso: 'centro.cm-prueba-sub', proyecto: 'centro', estado: 'completado', procesados: null, resumen: null, id_evento: 'puente:1:final', ocurrido_en: '2026-12-09T10:00:05.000Z', origen: 'centro', duracion_segundos: 5, lanzamiento_id: 'AbCdEfGhIjKlMnOpQrStUv', ejecucion_id: '1', execution_url: 'https://juvufu.duckdns.org/workflow/x/executions/1' }]
});

const eventoFallo = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Evento de fallo',
    parameters: {
      mode: 'runOnceForAllItems',
      language: 'javaScript',
      jsCode:
        "const v = $('Validar orden').first().json;\n" +
        "const e = $input.first().json.error;\n" +
        "const msg = typeof e === 'string' ? e : (e && e.message) || 'el destino falló';\n" +
        "const ini = new Date($('Evento iniciado').first().json.ocurrido_en);\n" +
        "return [{ json: { proceso: v.proceso, proyecto: v.proyecto, estado: 'fallido', procesados: null,\n" +
        "  resumen: String(msg).slice(0, 500),\n" +
        "  id_evento: 'puente:' + $execution.id + ':final', ocurrido_en: new Date().toISOString(), origen: 'centro',\n" +
        "  duracion_segundos: Math.max(0, Math.round((Date.now() - ini.getTime()) / 1000)),\n" +
        "  lanzamiento_id: v.lanzamiento_id, ejecucion_id: String($execution.id),\n" +
        "  execution_url: 'https://juvufu.duckdns.org/workflow/' + $workflow.id + '/executions/' + $execution.id } }];\n"
    },
    position: [2420, 220]
  },
  output: [{ proceso: 'centro.cm-prueba-sub', proyecto: 'centro', estado: 'fallido', procesados: null, resumen: 'Fallo provocado', id_evento: 'puente:1:final', ocurrido_en: '2026-12-09T10:00:05.000Z', origen: 'centro', duracion_segundos: 5, lanzamiento_id: 'AbCdEfGhIjKlMnOpQrStUv', ejecucion_id: '1', execution_url: 'https://juvufu.duckdns.org/workflow/x/executions/1' }]
});

const avisarFinal = node({
  type: 'n8n-nodes-base.httpRequest',
  version: 4.4,
  config: {
    name: 'Avisar: final',
    parameters: {
      method: 'POST',
      url: 'https://central-juvufu.duckdns.org/api/eventos',
      authentication: 'genericCredentialType',
      genericAuthType: 'httpHeaderAuth',
      sendBody: true,
      contentType: 'json',
      specifyBody: 'json',
      jsonBody: expr('{{ JSON.stringify($json) }}'),
      options: { timeout: 15000 }
    },
    credentials: { httpHeaderAuth: newCredential('CM · PUENTE') },
    position: [2640, 120]
  },
  output: [{ ok: true, duplicado: false }]
});

const nota = sticky(
  '## CM · PUENTE (Centro de mando, § A6.1)\n' +
  'Recibe las órdenes del Centro, **pregunta al Centro si las emitió él** (§ A20.4) y solo entonces ejecuta el destino del catálogo cerrado. ' +
  'Avisa «iniciado» y el final a `/api/eventos`.\n\n' +
  '**Credencial «CM · PUENTE»** (Header Auth): Name `Authorization`, Value `Bearer <token>`. La misma en los cinco nodos que la usan. ' +
  'El token lo pone `despliegue/poner_puente.sh`, que lo deja también en el servidor.\n\n' +
  '**Acción nueva:** una entrada en el catálogo de «Validar orden», una regla en «Según la acción» y su Execute Workflow, que termina en «Evento final» / «Evento de fallo».',
  [],
  { color: 4, position: [0, -120], width: 640, height: 260 }
);

export default workflow('cm-puente', 'CM · PUENTE')
  .add(entrada)
  .to(validar)
  .to(esValida
    .onTrue(aceptar.to(verificar.to(esVerificada.onTrue(
      eventoIniciado.to(avisarIniciado.to(porAccion.onCase(0,
        entradasPrueba.to(ejecutarPrueba)
      )))
    ))))
    .onFalse(rechazar))
  .add(ejecutarPrueba)
  .to(eventoFinal.to(avisarFinal))
  .add(ejecutarPrueba.onError(eventoFallo.to(avisarFinal)))
  .add(nota);
