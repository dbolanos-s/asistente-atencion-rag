# Resultados y errores

Medición del 22 de diciembre de 2026, en una laptop con Windows 11. Los datos completos están en [`datos/evaluacion/resultados/recuperacion.json`](../datos/evaluacion/resultados/recuperacion.json).

## 1. Búsqueda

Condiciones: 13 documentos, 49 secciones, modelo multilingual-e5-small int8, 30 preguntas con respuesta y 10 sin ella.

| Método | Puesto 1 | Entre las 3 primeras | Entre las 5 primeras |
|---|---|---|---|
| Por palabras | 11/30 (37 %) | 17/30 (57 %) | 19/30 (63 %) |
| **Semántica** | **20/30 (67 %)** | **25/30 (83 %)** | **27/30 (90 %)** |
| Híbrida | 17/30 (57 %) | 25/30 (83 %) | 25/30 (83 %) |

Latencia de la búsqueda, con el cálculo del vector incluido: 17,5 ms en la mediana y 24,5 ms en el percentil 95.

**Por qué no se usa la híbrida.** Suele mejorar los resultados, pero aquí los empeora: las preguntas usan palabras de la calle («quejarme», «plata») que no están en los documentos, y la búsqueda por palabras mete ruido.

### Las 10 preguntas que no quedaron en el puesto 1

| Pregunta | Puesto | Trajo primero | Posible causa (sin comprobar) |
|---|---|---|---|
| R02 «4 kilos de Guayaquil a Quito» | 2 | Tarifa en la misma ciudad | Dos secciones casi iguales |
| R03 «pesa poco pero es enorme» | 3 | Venta de cajas | «Peso volumétrico» es un término técnico |
| R04 «las islas» | 2 | Tarifa entre ciudades | No nombra a Galápagos |
| R05 «de Cuenca a Manta» | 4 | Entrega exprés | Exprés nombra a Cuenca |
| R06 «que llegue hoy mismo» | 4 | Cuando el estado no cambia | No dice «exprés» |
| R14 «una vajilla, ¿cómo la protejo?» | **Fuera** | Datos que se guardan | «Proteger» se confunde con datos |
| R18 «encebollado» | **Fuera** | Entrega exprés | Plato local; pesó más «Quito» |
| R21 «llegó roto, ¿hasta cuándo puedo quejarme?» | **Fuera** | Quién puede retirar | «Quejarme» frente a «reclamar» |
| R26 «no quiso recibir el producto» | 3 | Tiempo de respuesta | «Rechazo» frente a «no quiso» |
| R27 «cobrarle al comprador» | 2 | Cambio de dirección | No dice «contra entrega» |

Con R14, R18 y R21, el modelo no recibiría la sección correcta. El resultado esperado es un ticket innecesario, no una respuesta falsa; falta comprobarlo con el modelo.

### El filtro de similitud casi no distingue

El umbral (0,801) se eligió con las 16 preguntas de calibración, para no frenar ninguna que tuviera respuesta. En la prueba:

- Frena por error 0 de 30 preguntas con respuesta.
- Frena solo **1 de 10** preguntas sin respuesta.

E5 da similitudes altas a casi todo: «¿Tienen agencia en Loja?» obtiene 0,854, más que varias preguntas con respuesta. **La derivación correcta depende casi por completo del modelo de lenguaje y del filtro de citas.** El filtro de similitud solo ahorra llamadas en casos lejanos.

## 2. Respuestas con Claude: pendiente

No se ha hecho ninguna llamada a la API. El programa está listo y, al ejecutarlo, genera `respuestas.json`, con cada respuesta y cada borrador descartado, y `revision-manual.csv`, para que una persona juzgue si cada cita respalda la frase.

La calificación automática exige dos cosas: citar la sección esperada y contener el dato clave. Puede marcar como error una respuesta correcta dicha con otras palabras, por eso existe la revisión manual.

## 3. Qué comprueban las pruebas automáticas

73 pruebas de la API y 10 de la interfaz. Comprueban que el **programa** funciona: filtros, tickets, huecos, límites y errores. No dicen nada sobre la calidad de las respuestas del modelo.
