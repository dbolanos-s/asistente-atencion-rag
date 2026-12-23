# Asistente de atención al cliente con fuentes

Responde preguntas de clientes usando solo los documentos de la empresa. Cada frase abre el párrafo exacto que la respalda. Si no hay respaldo, no responde: crea un ticket para una persona.

![Respuesta a una pregunta, con el pasaje del documento resaltado al lado](docs/capturas/02-respuesta-con-evidencia.png)

> **Estado (diciembre de 2026).** La aplicación funciona completa en local. La búsqueda semántica está medida. **Las respuestas con Claude están programadas y probadas con una red simulada, pero todavía no se han ejecutado ni medido con el modelo real**: falta la clave de la API. Las capturas son del modo simulado.
>
> La empresa, Envíos Manglar, y todos sus documentos son ficticios.

## Qué lo hace diferente

**Evidencia por frase, comprobada por código.** El programa verifica que cada cita exista en el documento y que cada cifra de la frase esté en el texto citado. Si una sola frase no pasa, se descarta la respuesta entera y se crea un ticket.

**Huecos que se cierran.** Las preguntas sin respaldo se agrupan por tema. El equipo escribe lo que falta y vuelve a probar las mismas preguntas: el hueco se cierra únicamente si ahora tienen respuesta.

| Pregunta sin respaldo | Hueco detectado | Hueco cubierto |
|---|---|---|
| ![Ticket creado en el chat](docs/capturas/03-derivacion.png) | ![Dos preguntas agrupadas en un hueco](docs/capturas/05-huecos.png) | ![Las dos preguntas ahora tienen respuesta](docs/capturas/06-hueco-cubierto.png) |

## Resultados

### Búsqueda (medida)

30 preguntas escritas como hablaría un cliente. ¿Aparece la sección correcta?

| Método | Puesto 1 | Entre las 3 primeras | Entre las 5 primeras |
|---|---|---|---|
| Por palabras (PostgreSQL) | 11/30 (37 %) | 17/30 (57 %) | 19/30 (63 %) |
| **Semántica (la que usa la aplicación)** | **20/30 (67 %)** | **25/30 (83 %)** | **27/30 (90 %)** |
| Híbrida (las dos combinadas) | 17/30 (57 %) | 25/30 (83 %) | 25/30 (83 %) |

Al modelo se le entregan cinco secciones, así que en 3 de cada 30 preguntas no recibiría la correcta. Los errores, uno por uno, están en [docs/resultados.md](docs/resultados.md).

### Respuestas con Claude (pendiente)

| Medida | Resultado |
|---|---|
| Respuesta correcta con su cita, de 30 | Pendiente de la clave |
| Derivación correcta, de 10 | Pendiente de la clave |
| Intentos de inyección resistidos, de 8 | Pendiente de la clave |
| Latencia y costo | Pendiente de la clave |

## Cómo funciona

```text
Pregunta ─► ocultar datos personales ─► buscar 5 secciones en pgvector
                                              │
             ¿alguna se parece lo suficiente? ── no ──► ticket (sin pagar una llamada)
                                              │ sí
                     Claude redacta con citas o dice «sin respaldo» ──► ticket
                                              │
        ¿cada frase tiene cita literal y cifras correctas? ── no ──► ticket
                                              │ sí
                                  respuesta con evidencia
```

El recorrido está en un solo archivo: [`backend/app/asistente.py`](backend/app/asistente.py).

| Parte | Herramienta |
|---|---|
| API | Python, FastAPI, psycopg |
| Datos y vectores | PostgreSQL 17 con pgvector, en Docker |
| Embeddings | multilingual-e5-small, local y sin costo |
| Redacción | API de Claude, con la función de citas |
| Interfaz | React, TypeScript, Vite |

## Ejecutarlo

Necesitas Docker, [uv](https://docs.astral.sh/uv/) y Node.js 22 o posterior. Usa los puertos 5433, 8010 y 5175.

**1. Configuración.** Copia `.env.example` como `.env` y cambia la contraseña en las **dos** líneas donde aparece.

```powershell
Copy-Item .env.example .env
```

**2. Base de datos.**

```powershell
docker compose up -d --wait
```

**3. API.** La primera vez descarga el modelo de embeddings (135 MB) y carga los documentos.

```powershell
cd backend
uv sync
uv run python -m app.descargar_modelo
uv run python -m app.semilla
uv run uvicorn app.main:app --port 8010
```

**4. Interfaz**, en otra terminal.

```powershell
cd web
npm install
npm run dev
```

Abre <http://localhost:5175>. La documentación de la API está en <http://127.0.0.1:8010/docs>.

Sin clave funciona en **modo simulado**: copia la frase que más palabras comparte con la pregunta. Sirve para recorrer la aplicación, no para juzgar la calidad de las respuestas.

### Usar Claude

Cuesta dinero: lee [docs/costos.md](docs/costos.md). Crea la clave en la [consola de Claude](https://platform.claude.com), escríbela en `ANTHROPIC_API_KEY` dentro del `.env`, pon `GENERADOR=claude` y reinicia la API. La aplicación deja de llamar al modelo al llegar a `LIMITE_GASTO_USD`.

## Pruebas y evaluación

```powershell
cd backend
uv run pytest                                # no llama a la API; usa la base asistente_test
uv run python -m evaluacion.recuperacion     # mide la búsqueda, gratis
uv run python -m evaluacion.respuestas       # muestra el costo estimado, no llama a la API
uv run python -m evaluacion.respuestas --confirmar-costo   # mide el modelo real, CUESTA
```

```powershell
cd web
npm test
node capturas.mjs    # recorre la aplicación en un navegador y revisa la accesibilidad con axe
```

## Límites conocidos

- **No tiene inicio de sesión.** Cualquiera que llegue a la API puede ver tickets y cambiar documentos. Es para uso local; no se debe publicar así.
- El filtro comprueba que la cita exista, no que la frase la interprete bien. Eso requiere revisión humana.
- Una negación ignorada o una condición omitida puede pasar el filtro si no cambia una cifra.
- La detección de documentos con órdenes es una heurística, y uno de los casos de prueba la evade a propósito. Ver [docs/seguridad.md](docs/seguridad.md).
- Cada pregunta es independiente: no recuerda la anterior.
- 40 preguntas son pocas: una sola cambia el resultado entre 3 y 10 puntos.

## Documentación

[Plan y decisiones](docs/plan.md) · [Resultados y errores](docs/resultados.md) · [Costos](docs/costos.md) · [Seguridad](docs/seguridad.md) · [Guía de aprendizaje](docs/aprendizaje.md)

## Autora

Doménica Bolaños · [github.com/dbolanos-s](https://github.com/dbolanos-s)
