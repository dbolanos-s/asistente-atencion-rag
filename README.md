# Asistente de atención al cliente con fuentes

Asistente que responde preguntas frecuentes a partir de documentos, muestra de dónde sale cada respuesta y deriva el caso a una persona cuando no tiene respaldo suficiente.

> **Estado: en desarrollo.** Este documento es el plan. Usará documentos ficticios y no pedirá datos personales ni bancarios.

## Problema

Un asistente que responde sin fuente puede inventar un requisito o una tarifa. En atención al cliente, un "no lo sé, te paso con alguien" es mejor que una respuesta falsa.

## Alcance de la primera versión

- Responde solo con el contenido de los documentos cargados.
- Cita el documento y la sección que usó.
- Si no encuentra respaldo, no responde: crea un ticket.
- Registra cada pregunta, sus fuentes y si fue derivada.

**No incluye:** operaciones, consultas de saldo ni autenticación de clientes.

## Tecnologías previstas

| Parte | Herramienta |
|---|---|
| API | Python, FastAPI |
| Modelo de lenguaje | API de Claude |
| Búsqueda por significado | PostgreSQL con pgvector |
| Interfaz | React, TypeScript |
| Entorno local | Docker |

## Flujo

```text
Pregunta ──► Buscar fragmentos ──► ¿Hay respaldo? ──sí──► Respuesta con cita
                                         │
                                         no ──► Ticket para una persona
```

## Plan de trabajo

- [ ] Escribir entre 10 y 15 documentos ficticios de preguntas frecuentes
- [ ] Preparar 40 preguntas de prueba: 30 con respuesta en los documentos y 10 sin ella
- [ ] Cargar y dividir los documentos
- [ ] Implementar la búsqueda y medir si trae el fragmento correcto
- [ ] Generar la respuesta con cita
- [ ] Derivar a un ticket cuando no haya respaldo
- [ ] Crear la interfaz de chat
- [ ] Publicar los resultados de la prueba, incluidos los errores

## Cómo se evaluará

| Medida | Qué comprueba |
|---|---|
| Fragmento correcto recuperado | Que la búsqueda encuentre la fuente |
| Respuesta respaldada por la cita | Que no invente |
| Derivación correcta | Que las 10 preguntas sin respuesta terminen en ticket |

Los resultados se publicarán aquí cuando existan. Las claves de la API van en variables de entorno y nunca en el repositorio.

## Autora

Doménica Bolaños · [github.com/dbolanos-s](https://github.com/dbolanos-s)
