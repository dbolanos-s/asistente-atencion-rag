# Seguridad

Principio: los documentos y las preguntas son **datos, nunca instrucciones**.

| Riesgo | Defensa | Comprobado | Límite |
|---|---|---|---|
| La pregunta intenta dar órdenes | Va en JSON, separada de las instrucciones; el modelo no tiene herramientas | Prueba de que el texto nunca llega al *system prompt* | La demostración no interpreta instrucciones; con Claude nunca se midió |
| Un documento trae órdenes ocultas | Queda «en revisión» y no se busca en él hasta que alguien lo apruebe | 3 de los 4 documentos de ataque se retienen | El cuarto (I07) está escrito para evadir la heurística, y la evade |
| El modelo obedece y afirma algo falso | El filtro B exige cita literal y cifras presentes | Prueba con un modelo falso que obedece: la respuesta se descarta | Un texto falso que **sí** está en un documento publicado se puede citar |
| Datos personales en la pregunta | Se ocultan correos, tarjetas, cédulas, teléfonos y guías antes de guardar o enviar | Pruebas por formato | Los nombres y direcciones no se detectan |
| Gasto sin control | API de pago desactivada con dos ajustes; límite acumulado si se activara | Pruebas del bloqueo y del corte | Con peticiones simultáneas puede pasarse por algunas llamadas |
| Otra página web usa la API local | Se rechazan escrituras desde otros orígenes | Prueba con un origen ajeno | No reemplaza un inicio de sesión |
| Secretos en Git | `.env` ignorado; `.env.example` sin claves | `git check-ignore .env` | |

En la opción de Claude, desactivada: la guía de Anthropic recomienda entregar el contenido de terceros dentro de `tool_result`. Aquí se usan bloques `document` porque la función de citas trabaja sobre ellos y la aplicación no usa herramientas. Es una concesión consciente, compensada con el filtro B.

**Antes de publicarlo** harían falta: inicio de sesión y roles para tickets y documentos, límite de peticiones por cliente, HTTPS y una política de borrado de las preguntas guardadas.
