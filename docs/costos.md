# Opción de Claude y su costo

**La demostración no usa Claude y no cuesta nada. Gasto total del proyecto: 0 USD.**

La integración queda en el código como opción desactivada: programada y probada con red simulada, nunca ejecutada con el modelo real. Evaluarla no es una tarea pendiente; se decidió cerrar el proyecto sin ese gasto. Lo que sigue es la estimación que sustentó la decisión.

Precios de la [página oficial](https://platform.claude.com/docs/en/about-claude/pricing), consultados el 22/12/2026. La evaluación haría 48 llamadas: 40 preguntas y 8 intentos de inyección.

| Modelo | Entrada / salida, por millón de tokens | Evaluación, estimado | Evaluación, peor caso | Por pregunta, estimado |
|---|---|---|---|---|
| `claude-opus-5-6` | 4,00 / 20,00 USD | 0,82 USD | 4,18 USD | 0,017 USD |
| `claude-sonnet-5-6` | 2,00 / 10,00 USD | 0,41 USD | 2,09 USD | 0,009 USD |
| `claude-haiku-5-5` | 0,10 / 0,50 USD | 0,02 USD | 0,10 USD | 0,0004 USD |

**Cómo se calculó.** Unos 84 000 tokens de entrada, a 2,5 caracteres por token más 700 por llamada para la función de citas. La salida supone 500 tokens por respuesta; el peor caso usa el tope de 4000. Son supuestos: ninguno se comprobó con llamadas reales.

**Mínimo para empezar.** Una cuenta nueva no trae crédito gratis y la compra mínima es de 5 USD.

**Seguros contra el gasto**

1. `GENERADOR=extractivo` es el valor por defecto, aunque exista una clave en el equipo.
2. Con `GENERADOR=claude`, la API y la evaluación se niegan a arrancar si `PERMITIR_API_DE_PAGO` no es `true`.
3. La evaluación pide además `--confirmar-costo`.
4. Las pruebas automáticas bloquean la red.
5. Si alguien activara todo, `LIMITE_GASTO_USD=2.00` corta las llamadas al alcanzar ese gasto registrado.
