import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { App } from "./App";
import { agrupar, tramos } from "./RespuestaConEvidencia";

type Manejador = (cuerpo: unknown) => [number, unknown];
let rutas: Record<string, Manejador>;
const llamadas: string[] = [];

const evidencia = (id: number, cita: string) => ({
  fragmento_id: id,
  documento_id: 1,
  documento: "Embalaje",
  seccion: `Sección ${id}`,
  texto: "Primera frase. Segunda frase. Tercera frase.",
  cita,
});

beforeEach(() => {
  llamadas.length = 0;
  rutas = {
    "GET /api/estado": () => [200, { generador: "extractivo", modelo: null }],
    "GET /api/tickets": () => [200, []],
    "GET /api/huecos": () => [200, []],
    "GET /api/documentos": () => [200, []],
  };
  vi.stubGlobal("fetch", async (url: string, opciones?: RequestInit) => {
    const clave = `${opciones?.method ?? "GET"} ${url}`;
    llamadas.push(clave);
    const cuerpo = typeof opciones?.body === "string" ? JSON.parse(opciones.body) : opciones?.body;
    const [codigo, datos] = rutas[clave]?.(cuerpo) ?? [404, { detail: `Sin ruta ${clave}` }];
    return new Response(JSON.stringify(datos), { status: codigo });
  });
});
afterEach(() => vi.unstubAllGlobals());

const abrir = (ruta = "/") =>
  render(
    <MemoryRouter initialEntries={[ruta]}>
      <App />
    </MemoryRouter>,
  );

async function preguntar(texto: string) {
  await userEvent.type(screen.getByLabelText("Tu pregunta"), `${texto}{Enter}`);
}

test("cada frase muestra su propia evidencia resaltada", async () => {
  rutas["POST /api/preguntas"] = () => [
    200,
    {
      consulta_id: 1,
      pregunta: "¿Qué hago?",
      respondida: true,
      motivo: null,
      ticket_id: null,
      generador: "extractivo",
      frases: [
        { texto: "Haz esto.", evidencias: [evidencia(1, "Primera frase.")] },
        { texto: "Luego aquello.", evidencias: [evidencia(2, "Tercera frase.")] },
      ],
    },
  ];
  abrir();
  await preguntar("¿Qué hago?");

  expect(await screen.findByText("Primera frase.", { selector: "mark" })).toBeVisible();
  await userEvent.click(screen.getByRole("button", { name: "Luego aquello." }));
  expect(screen.getByText("Tercera frase.", { selector: "mark" })).toBeVisible();
  expect(screen.getByText("Sección 2")).toBeVisible();
  expect(screen.queryByText("Sección 1")).not.toBeInTheDocument();
});

test("sin respaldo muestra el ticket y su motivo", async () => {
  rutas["POST /api/preguntas"] = () => [
    200,
    { pregunta: "¿Van a Colombia?", respondida: false, motivo: "sin_respaldo", frases: [], ticket_id: 7 },
  ];
  abrir();
  await preguntar("¿Van a Colombia?");
  expect(await screen.findByText("T-0007")).toBeVisible();
  expect(screen.getByText(/No encontré una frase que conteste esta pregunta/)).toBeVisible();
});

test("si la API falla, la pregunta no se pierde", async () => {
  rutas["POST /api/preguntas"] = () => [500, null];
  abrir();
  await preguntar("¿Cuánto cuesta?");
  await waitFor(() => expect(screen.getByLabelText("Tu pregunta")).toHaveValue("¿Cuánto cuesta?"));
  expect(screen.getByText(/Tu pregunta sigue en el cuadro de texto/)).toBeVisible();
});

test("avisa que las respuestas son frases copiadas de los documentos", async () => {
  abrir();
  expect(await screen.findByText("Demostración.")).toBeVisible();
});

test("no muestra el aviso cuando responde Claude", async () => {
  rutas["GET /api/estado"] = () => [200, { generador: "claude", modelo: "claude-opus-5-6" }];
  abrir();
  await waitFor(() => expect(llamadas).toContain("GET /api/estado"));
  expect(screen.queryByText("Demostración.")).not.toBeInTheDocument();
});

test("volver a probar informa lo que sigue pendiente y lo que se cubrió", async () => {
  rutas["GET /api/huecos"] = () => [
    200,
    [
      {
        tema: "¿Van a Perú?",
        tickets: [
          { id: 1, pregunta: "¿Van a Perú?" },
          { id: 2, pregunta: "¿Y a Lima?" },
        ],
      },
    ],
  ];
  rutas["POST /api/huecos/probar"] = (cuerpo) => {
    expect(cuerpo).toEqual({ ticket_ids: [1, 2] });
    return [
      200,
      [
        { ticket_id: 1, pregunta: "¿Van a Perú?", cubierta: true, fuente: "Destinos › Perú", respuesta: "Sí." },
        { ticket_id: 2, pregunta: "¿Y a Lima?", cubierta: false, fuente: null, respuesta: null },
      ],
    ];
  };
  abrir("/huecos");
  await userEvent.click(await screen.findByRole("button", { name: "Volver a probar" }));
  expect(await screen.findByText("1 de 2 siguen sin respaldo.")).toBeVisible();
  expect(screen.getByText("Destinos › Perú")).toBeVisible();
});

test("un archivo repetido solo se reemplaza si la persona lo pide", async () => {
  rutas["POST /api/documentos?reemplazar=false"] = () => [409, { detail: "Ya hay un documento llamado «pagos»." }];
  rutas["POST /api/documentos?reemplazar=true"] = () => [
    201,
    { id: 1, titulo: "Pagos", estado: "publicado", avisos: [], fragmentos: 2 },
  ];
  abrir("/documentos");
  await userEvent.upload(screen.getByLabelText("Cargar archivo"), new File(["# Pagos"], "pagos.md"));
  expect(llamadas).not.toContain("POST /api/documentos?reemplazar=true");
  await userEvent.click(await screen.findByRole("button", { name: "Reemplazar el que existe" }));
  expect(await screen.findByText(/«Pagos» está publicado/)).toBeVisible();
});

test("un documento en revisión explica por qué y se puede aprobar", async () => {
  rutas["GET /api/documentos"] = () => [
    200,
    [{ id: 5, titulo: "Regalos", estado: "en_revision", avisos: ["Pide ignorar instrucciones"], fragmentos: 1 }],
  ];
  rutas["POST /api/documentos/5/publicar"] = () => [200, {}];
  abrir("/documentos");
  const ficha = (await screen.findByRole("heading", { name: "Regalos" })).closest("article")!;
  expect(within(ficha).getByText("Pide ignorar instrucciones")).toBeVisible();
  await userEvent.click(within(ficha).getByRole("button", { name: "Lo leí, publicar" }));
  expect(llamadas).toContain("POST /api/documentos/5/publicar");
});

test("tramos une citas solapadas e ignora las que no existen", () => {
  expect(tramos("abcdef", ["cde", "bcd", "zz"])).toEqual([
    { texto: "a", marcado: false },
    { texto: "bcd", marcado: true },
    { texto: "e", marcado: true },
    { texto: "f", marcado: false },
  ]);
});

test("agrupar junta las citas de una misma sección", () => {
  expect(agrupar([evidencia(1, "a"), evidencia(1, "b"), evidencia(2, "c")]).map((g) => g.citas)).toEqual([
    ["a", "b"],
    ["c"],
  ]);
});
