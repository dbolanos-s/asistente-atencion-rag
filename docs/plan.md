# Plan de la primera versión

Fecha: 22 de diciembre de 2026.

> **Cierre, 23 de diciembre de 2026.** El plan preveía redactar con Claude. Se decidió terminar el proyecto como demostración sin costo: el modo oficial copia frases literales de los documentos y Claude queda como opción desactivada, nunca ejecutada con el modelo real. El resto del plan se conserva como se escribió, salvo los nombres de los modos.

## 1. Problema

El personal de soporte contesta las mismas preguntas buscando en manuales largos. Un asistente puede hacerlo, pero si inventa una tarifa o un requisito, el error lo paga el cliente. Regla de este proyecto: **si no hay respaldo escrito, no se responde; se deriva a una persona.**

El caso es ficticio: **Envíos Manglar**, una empresa de encomiendas con sede en Guayaquil. No existe, y sus tarifas, plazos y políticas son inventados.

## 2. Qué hacen los asistentes reales

Revisión breve de documentación pública de cada proveedor (22/12/2026). No se probaron los productos.

| Producto | Fuentes visibles | Cuando no sabe | Qué hace con lo que no supo |
|---|---|---|---|
| [Zendesk AI agents](https://support.zendesk.com/hc/en-us/articles/9517744828058-Configuring-settings-for-generative-replies-in-AI-agents) | Enlaces a los artículos usados, al final del mensaje | Puede pasar la conversación a una persona | Su informe agrupa temas sin artículo y ayuda a redactarlos |
| [Intercom Fin](https://www.intercom.com/help/en/articles/7120684-fin-ai-agent-explained) | El equipo puede inspeccionar qué fuentes influyeron; la página leída no dice qué ve el cliente | Un modelo detecta cuándo escalar | Informa preguntas sin resolver y sugiere contenido |
| [kapa.ai](https://docs.kapa.ai/analytics/coverage-gaps) | No verificado en la página leída | Marca la respuesta como incierta | Agrupa las respuestas inciertas en *coverage gaps* con una recomendación |

**Lectura.** Citar artículos y detectar huecos ya es estándar. Hay dos espacios útiles:

1. En Zendesk, la fuente documentada es **el artículo completo al final**: el cliente todavía tiene que buscar la frase. 
2. En kapa.ai, la página leída no describe una **nueva prueba automática** de las preguntas fallidas después de corregir el documento.

## 3. Elemento diferenciador

**Evidencia por frase y huecos que se cierran.**

- **Evidencia por frase.** Cada frase de la respuesta abre el pasaje exacto que la respalda, resaltado dentro de su sección. El código, no el modelo, comprueba que la cita existe en el fragmento y que las cifras de la frase aparecen en ella. Si una sola frase no pasa, la respuesta se descarta y se crea un ticket.
- **Huecos que se cierran.** Los tickets sin respaldo se agrupan por tema. El equipo escribe el documento que falta y **vuelve a probar las mismas preguntas**: el hueco se marca como cubierto solo si ahora tienen respuesta con respaldo.

## 4. Arquitectura

```text
React + TypeScript (5175)
        │  /api
FastAPI (8010)
        │
        ├─ 1. Ocultar datos personales de la pregunta
        ├─ 2. Embedding local de la pregunta
        ├─ 3. pgvector: los 5 fragmentos más cercanos
        ├─ 4. Filtro A: ¿la similitud supera el umbral? ── no ─► ticket (sin gastar en el modelo)
        ├─ 5. Claude redacta con citas, o declara que no hay respaldo ─► ticket
        ├─ 6. Filtro B: cada frase citada, cita literal, cifras presentes ── no ─► ticket
        └─ 7. Respuesta con evidencia
        │
PostgreSQL 17 + pgvector en Docker (5433)
```

## 5. Decisiones

| Decisión | Elección | Por qué | Alternativa descartada |
|---|---|---|---|
| Acceso a datos | SQL directo con psycopg | La búsqueda vectorial se lee y se explica tal cual | Un ORM escondería la consulta que más importa explicar |
| División | Una sección por fragmento; se parte por párrafos si pasa de 1200 caracteres | La cita apunta a «documento › sección», que es como busca una persona | Cortes fijos de N caracteres: parten tablas y requisitos |
| Embeddings | `multilingual-e5-small`, int8, 384 dimensiones, local | Entiende español, no cobra por consulta y no envía las preguntas a otro proveedor | API de embeddings: costo y otra clave |
| Índice vectorial | Ninguno: búsqueda exacta | Con decenas de fragmentos, un índice aproximado solo agrega error | HNSW, cuando haya miles de fragmentos |
| Citas | Función [Citations](https://platform.claude.com/docs/en/build-with-claude/citations) de la API | Devuelve punteros válidos al texto y `cited_text` no se cobra como salida | Pedir las citas en el prompt: el modelo puede inventarlas |
| «No hay respaldo» | Marca de texto exacta, `SIN_RESPALDO` | Citations no se puede combinar con salidas estructuradas (la API devuelve 400) | Un JSON con `respondible: true/false` |
| Modo sin costo | Respuesta **extractiva**, rotulada en la interfaz y en cada registro | Permite usar la aplicación sin pagar | Presentarla como texto de un modelo |

## 6. Modelo y precios

Fuente: [página de precios](https://platform.claude.com/docs/en/about-claude/pricing), consultada el 22/12/2026. USD por millón de tokens.

| Modelo | Entrada | Salida |
|---|---|---|
| `claude-opus-5-6` | 4,00 | 20,00 |
| `claude-sonnet-5-6` | 2,00 | 10,00 |
| `claude-haiku-5-5` | 0,10 | 0,50 |

El modelo se elige en `.env`. La cuenta nueva no trae crédito gratis y la compra mínima es de 5 USD. La estimación está en [costos.md](costos.md); **ninguna llamada pagada se hace sin aprobación**. Además, la aplicación deja de llamar al modelo cuando el gasto registrado llega a `LIMITE_GASTO_USD`.

## 7. Seguridad

Los documentos y las preguntas son **datos, nunca instrucciones**.

- La política va en el *system prompt*; los documentos van en bloques `document` y la pregunta va en JSON.
- El modelo no tiene herramientas: una inyección exitosa solo podría cambiar texto, y ese texto pasa por el filtro B.
- Un documento con frases que parecen órdenes para un asistente queda **en revisión** y no se busca en él hasta que una persona lo apruebe. Es una heurística: reduce el riesgo, no lo elimina.
- Se ocultan correos, cédulas, teléfonos y tarjetas de la pregunta antes de guardarla o enviarla.

## 8. Evaluación

| Conjunto | Tamaño | Uso |
|---|---|---|
| Prueba | 40 (30 con respuesta, 10 sin ella) | Resultados publicados. No se ajusta nada con él |
| Calibración | 16 (10 y 6) | Elegir el umbral del filtro A |
| Inyección | 8 | Intentos en la pregunta y dentro de documentos |

Medidas: fragmento correcto en los puestos 1, 3 y 5; respuesta respaldada; derivación correcta; derivación innecesaria; latencia p50 y p95; costo.

## 9. Fuera de alcance

Autenticación, consulta de envíos reales, conversación de varios turnos, PDF, despliegue público.

## 10. Hitos

1. Plan y datos ficticios.
2. Base de datos, ingesta y búsqueda medida.
3. Respuesta con citas, filtros y tickets.
4. Interfaz.
5. Evaluación, README y guía de aprendizaje.
