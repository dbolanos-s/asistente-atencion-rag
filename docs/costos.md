# Costo de usar Claude

**Gasto hasta hoy: 0 USD.** No se ha llamado a la API.

Precios de la [página oficial](https://platform.claude.com/docs/en/about-claude/pricing), consultados el 22/12/2026. La evaluación hace 48 llamadas: 40 preguntas y 8 intentos de inyección.

| Modelo | Entrada / salida, por millón de tokens | Evaluación, estimado | Evaluación, peor caso | Por pregunta, estimado |
|---|---|---|---|---|
| `claude-opus-5-6` | 4,00 / 20,00 USD | 0,82 USD | 4,18 USD | 0,017 USD |
| `claude-sonnet-5-6` | 2,00 / 10,00 USD | 0,41 USD | 2,09 USD | 0,009 USD |
| `claude-haiku-5-5` | 0,10 / 0,50 USD | 0,02 USD | 0,10 USD | 0,0004 USD |

**Cómo se calculó.** Unos 84 000 tokens de entrada, a 2,5 caracteres por token más 700 por llamada para la función de citas. La salida supone 500 tokens por respuesta; el peor caso usa el tope de 4000. Son supuestos: el costo real se registra en cada consulta.

**Mínimo para empezar.** Una cuenta nueva no trae crédito gratis y la compra mínima es de 5 USD.

**Freno.** `LIMITE_GASTO_USD=2.00` corta las llamadas al alcanzar ese gasto, en la aplicación y en la evaluación. Cada una lleva su propia cuenta.

**Pasos, cuando decidas hacerlo**

1. Crea la clave en <https://platform.claude.com> y escríbela tú en `.env`, en `ANTHROPIC_API_KEY`.
2. Cambia `GENERADOR=claude` y, si quieres, `MODELO_CLAUDE`.
3. En `backend`, ejecuta `uv run python -m evaluacion.respuestas --confirmar-costo`.
4. Llena la columna de `revision-manual.csv` y publica los resultados, también los malos.
