# Asistente de atención al cliente con fuentes

Responde preguntas de clientes usando solo los documentos de la empresa. Cada frase abre el párrafo exacto que la respalda. Si no hay respaldo, no responde: crea un ticket para una persona.

![Respuesta a una pregunta, con el pasaje del documento resaltado al lado](docs/capturas/02-respuesta-con-evidencia.png)

> **Proyecto de demostración, terminado en diciembre de 2026.** Funciona completo en local y sin costo. Busca por significado en pgvector y responde con **una frase copiada literalmente** de los documentos, junto a su fuente. No es texto generado por IA.
>
> La integración con la API de Claude está incluida como opción desactivada: **programada y probada con red simulada, nunca ejecutada con el modelo real**.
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

Se usan las cinco primeras, así que en 3 de las 30 preguntas falta la correcta. Los errores, uno por uno, están en [docs/resultados.md](docs/resultados.md).

### Respuestas de la demostración (medidas)

Las mismas 30 preguntas, más 10 que los documentos no responden:

| Medida | Resultado |
|---|---|
| Respuesta correcta con su fuente | 3/30 (10 %) |
| Preguntas con respuesta que terminaron en ticket | 26/30 (87 %) |
| Preguntas sin respuesta que terminaron en ticket | 9/10 (90 %) |

**El modo sin costo responde poco.** Solo contesta si una frase comparte más de la mitad de las palabras de la pregunta. Funciona con preguntas parecidas al texto del documento, como los ejemplos de la pantalla inicial; con lenguaje de la calle casi siempre crea un ticket. La búsqueda sí suele encontrar la sección: lo que falta es redactar a partir de ella.

## Cómo funciona

```text
Pregunta ─► ocultar datos personales ─► buscar 5 secciones en pgvector
                                              │
             ¿alguna se parece lo suficiente? ── no ──► ticket
                                              │ sí
          copiar la frase que mejor coincide, o «sin respaldo» ──► ticket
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
| Respuesta | Extractiva: una frase literal del documento, sin IA generativa |
| Opción desactivada | API de Claude, con la función de citas |
| Interfaz | React, TypeScript, Vite |

## Encenderlo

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

Las siguientes veces solo hacen falta tres órdenes: `docker compose up -d --wait`, la de `uvicorn` y `npm run dev`.

## Apagarlo

Pulsa `Ctrl+C` en las terminales de la API y de la interfaz. Luego, en la raíz:

```powershell
docker compose stop
```

Los datos se conservan. No uses `docker compose down -v`: borra la base.

## Sin gastos

Ninguna orden de este README llama a una API de pago, aunque haya una clave en el equipo. Usar Claude exigiría cambiar **dos** ajustes del `.env` (`GENERADOR` y `PERMITIR_API_DE_PAGO`) y poner una clave; si falta alguno, la API no arranca. Los detalles están en [docs/costos.md](docs/costos.md).

## Pruebas y evaluación

```powershell
cd backend
uv run pytest                                # usa la base asistente_test y bloquea la red
uv run python -m evaluacion.recuperacion     # mide la búsqueda
uv run python -m evaluacion.respuestas       # mide las respuestas de la demostración
```

```powershell
cd web
npm test
node capturas.mjs    # recorre la aplicación en un navegador y revisa la accesibilidad con axe
```

## Límites conocidos

- **No tiene inicio de sesión.** Cualquiera que llegue a la API puede ver tickets y cambiar documentos. Es para uso local; no se debe publicar así.
- Una frase copiada puede ser real y no contestar: a «¿Tienen agencia en Loja?» responde dónde está la agencia de Guayaquil.
- El filtro comprueba que la cita exista, no que la frase la interprete bien. Eso requiere revisión humana.
- Una negación ignorada o una condición omitida puede pasar el filtro si no cambia una cifra.
- La detección de documentos con órdenes es una heurística, y uno de los casos de prueba la evade a propósito. Ver [docs/seguridad.md](docs/seguridad.md).
- Cada pregunta es independiente: no recuerda la anterior.
- 40 preguntas son pocas: una sola cambia el resultado entre 3 y 10 puntos.

## Documentación

[Plan y decisiones](docs/plan.md) · [Resultados y errores](docs/resultados.md) · [Opción de Claude y costos](docs/costos.md) · [Seguridad](docs/seguridad.md) · [Guía de aprendizaje](docs/aprendizaje.md)

## Autora

Doménica Bolaños · [github.com/dbolanos-s](https://github.com/dbolanos-s)
