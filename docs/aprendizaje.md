# Guía de aprendizaje

Para que puedas explicar y defender el proyecto. Un consejo: lee el código de cada hito antes de las respuestas.

## Hito 1. Plan y datos ficticios

**Qué se hizo y por qué.** Se escribieron 13 documentos y tres grupos de preguntas *antes* del código, para no acomodar las preguntas a lo que el sistema ya sabía hacer. Hay preguntas trampa: «¿Tienen agencia en Loja?» trata un tema que existe, pero el dato no está.

**Lee:** `docs/plan.md`, `datos/evaluacion/prueba.json`, `datos/documentos/01-tarifas.md`.

**Preguntas de entrevista**

1. *¿Qué es RAG?* Generación aumentada por recuperación: primero se buscan textos relacionados con la pregunta y luego un modelo responde usando esos textos, no su memoria. Mi demostración hace la primera parte y copia una frase literal; la parte que genera texto está programada, pero desactivada.
2. *¿Por qué no entrenar un modelo con los documentos?* Porque cambiarían los precios y habría que reentrenar, y porque un modelo entrenado no puede señalar de qué párrafo salió una frase.
3. *¿Por qué separar calibración y prueba?* Si ajusto el umbral con las mismas preguntas con las que mido, el resultado sale mejor de lo que será con preguntas nuevas.

**Tu turno.** Agrega a `prueba.json` dos preguntas que haría alguien de tu familia y ejecuta la medición. ¿Las encuentra?

## Hito 2. Ingesta y búsqueda

**Qué se hizo y por qué.** Cada sección es un fragmento, porque así la cita dice «documento › sección». Un modelo local convierte cada fragmento en 384 números, y pgvector busca los más cercanos a la pregunta. Se midió por separado: si la búsqueda no trae la sección correcta, ningún modelo de lenguaje lo arregla.

**Lee:** `backend/app/division.py`, `embeddings.py`, `busqueda.py` y `evaluacion/recuperacion.py`.

**Preguntas de entrevista**

1. *¿Qué es un embedding?* Una lista de números que representa el significado de un texto. Dos textos parecidos quedan cerca aunque usen palabras distintas.
2. *¿Qué hace `<=>`?* Es la distancia coseno de pgvector: compara la dirección de dos vectores. Uso 1 menos la distancia como similitud.
3. *¿Por qué no hay un índice HNSW?* Con 49 fragmentos la búsqueda exacta tarda milisegundos. HNSW es aproximado: gana velocidad con muchos datos a cambio de perder algún resultado.
4. *¿Qué tan buena es tu búsqueda?* Trae la sección correcta entre las cinco primeras en 27 de 30 preguntas; por palabras, 19 de 30. Falla con términos locales como «encebollado».
5. *¿Por qué no usaste la búsqueda híbrida?* La medí y salió peor: 25 de 30.

**Tu turno.** En `documentos.py`, el vector incluye el título y la sección. Quítalos en `guardar`, ejecuta `evaluacion.recuperacion` y compara. Después deshaz el cambio.

## Hito 3. Respuesta, filtros y tickets

**Qué se hizo y por qué.** La demostración copia una frase literal y no usa IA generativa. El mismo flujo admite un modelo de lenguaje, que tampoco tendría la última palabra: `verificacion.py` comprueba cada frase con reglas simples. Cuando algo falla, el resultado siempre es el mismo: un ticket.

**Lee, en este orden:** `backend/app/asistente.py`, `generador.py`, `verificacion.py` y `tests/test_verificacion.py`.

**Preguntas de entrevista**

1. *¿Cómo evitas que invente?* La demostración solo copia frases que existen, así que no redacta nada propio; aun así puede copiar una que no contesta. Para el modo con Claude hay tres capas: recibe solo los documentos encontrados, debe citar cada frase y el código verifica la cita y las cifras.
2. *¿Por qué no pediste un JSON?* La función de citas de la API no se puede combinar con salidas estructuradas; preferí citas confiables y una marca de texto para «sin respaldo».
3. *¿Qué es una inyección de prompt?* Texto que intenta pasar por instrucción. Trato preguntas y documentos como datos, el modelo no tiene herramientas y un documento sospechoso espera aprobación humana.
4. *¿Cómo pruebas código que llama a una API de pago?* `Generador` es una interfaz. En las pruebas uso un generador falso o el SDK real con la red reemplazada, así que no gasto nada.
5. *¿Usa Claude?* **Di la verdad:** «La integración está programada y probada con red simulada, pero nunca la ejecuté con el modelo real. La demostración responde con frases literales, sin costo».

**Tu turno.** Escribe una prueba para esta frase con la cita «Se hacen dos intentos.»: «No se hacen dos intentos». Verás que el filtro la acepta. ¿Cómo lo detectarías?

## Hito 4. Interfaz

**Qué se hizo y por qué.** El amarillo se usa solo para evidencia, y los documentos tienen otra tipografía que el asistente: se distingue quién habla sin leer una etiqueta. En el celular, la fuente queda debajo de la respuesta.

**Lee:** `web/src/RespuestaConEvidencia.tsx`, `Chat.tsx`, `useCarga.ts` y `web/capturas.mjs`.

**Preguntas de entrevista**

1. *¿Por qué el estado de la conversación está en `App`?* Al cambiar de página, `Chat` se desmonta y perdería sus datos. `App` permanece.
2. *¿Qué hace la variable `vigente` en `useCarga`?* Evita que una respuesta que llega tarde actualice un componente que ya no está o reemplace datos más nuevos.
3. *¿Cómo cuidaste la accesibilidad?* Se maneja con teclado, un lector de pantalla recibe un aviso con cada respuesta y axe revisó las pantallas sin encontrar fallas. Axe no detecta todo: falta probar con un lector de pantalla real.
4. *¿Por qué una frase es un `span` con rol de botón?* Un `button` no se parte entre líneas como el texto. A cambio, tuve que programar Enter y la barra espaciadora.

**Tu turno.** Agrega a la bandeja de tickets un filtro por motivo, con su prueba en `App.test.tsx`.

## Hito 5. Evaluación

**Qué se hizo y por qué.** Se publicaron también los errores. Un resultado de 90 % con sus tres fallos explicados convence más que un 100 % sin detalle.

**Lee:** `docs/resultados.md`, `backend/evaluacion/respuestas.py` y `backend/tests/test_evaluacion.py`.

**Preguntas de entrevista**

1. *¿Qué mides además de aciertos?* Derivación innecesaria. Un asistente que siempre deriva nunca inventa, pero no sirve.
2. *¿Qué es el percentil 95 y por qué usarlo?* El 95 % de las consultas tarda eso o menos. El promedio esconde las lentas.
3. *¿Qué resultado te sorprendió?* El filtro de similitud frena solo 1 de 10 preguntas sin respuesta. El modelo de embeddings da valores altos a casi todo, así que la decisión depende de los otros filtros. También que encontrar no es responder: la búsqueda acierta en 27 de 30, pero el modo extractivo contesta bien solo 3.
4. *¿Qué harías con más tiempo?* Elegir la frase por significado y no por palabras, ajustándolo con las preguntas de calibración; probar un modelo de reordenamiento y ampliar las preguntas con dudas de clientes reales.

**Tu turno.** Ejecuta `uv run python -m evaluacion.respuestas` (es gratis) y abre `respuestas.json`. Explica con tus palabras por qué falló R24.
