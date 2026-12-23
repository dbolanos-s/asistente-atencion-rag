export type Evidencia = {
  fragmento_id: number;
  documento_id: number;
  documento: string;
  seccion: string;
  texto: string;
  cita: string;
};

export type Frase = { texto: string; evidencias: Evidencia[] };

export type Respuesta = {
  consulta_id: number;
  pregunta: string;
  respondida: boolean;
  motivo: string | null;
  frases: Frase[];
  ticket_id: number | null;
  generador: "simulado" | "claude";
};

export type EstadoTicket = "abierto" | "en_curso" | "resuelto";

export type Ticket = {
  id: number;
  pregunta: string;
  motivo: string;
  estado: EstadoTicket;
  nota: string;
  creado_en: string;
  actualizado_en: string;
};

export type Hueco = { tema: string; tickets: { id: number; pregunta: string }[] };

export type ResultadoPrueba = {
  ticket_id: number;
  pregunta: string;
  cubierta: boolean;
  fuente: string | null;
  respuesta: string | null;
};

export type Documento = {
  id: number;
  nombre: string;
  titulo: string;
  estado: "publicado" | "en_revision";
  avisos: string[];
  fragmentos: number;
  actualizado_en: string;
  contenido?: string;
};

export type EstadoSistema = {
  generador: "simulado" | "claude";
  modelo: string | null;
  embedder: string;
  gasto_usd: number;
  limite_gasto_usd: number;
};

export class ErrorApi extends Error {
  constructor(
    mensaje: string,
    readonly codigo: number,
  ) {
    super(mensaje);
  }
}

async function pedir<T>(ruta: string, opciones?: RequestInit): Promise<T> {
  let respuesta: Response;
  try {
    respuesta = await fetch(`/api${ruta}`, opciones);
  } catch {
    throw new ErrorApi("No hay conexión con el servidor. Revisa que la API esté encendida.", 0);
  }
  if (!respuesta.ok) {
    const cuerpo = await respuesta.json().catch(() => null);
    const detalle = typeof cuerpo?.detail === "string" ? cuerpo.detail : null;
    throw new ErrorApi(detalle ?? "El servidor no pudo completar la acción. Vuelve a intentarlo.", respuesta.status);
  }
  return respuesta.status === 204 ? (undefined as T) : respuesta.json();
}

const json = (metodo: string, cuerpo: unknown): RequestInit => ({
  method: metodo,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(cuerpo),
});

export const api = {
  estado: () => pedir<EstadoSistema>("/estado"),
  preguntar: (pregunta: string) => pedir<Respuesta>("/preguntas", json("POST", { pregunta })),
  tickets: () => pedir<Ticket[]>("/tickets"),
  actualizarTicket: (id: number, estado: EstadoTicket, nota: string) =>
    pedir<Ticket>(`/tickets/${id}`, json("PATCH", { estado, nota })),
  huecos: () => pedir<Hueco[]>("/huecos"),
  probarHueco: (ticket_ids: number[]) =>
    pedir<ResultadoPrueba[]>("/huecos/probar", json("POST", { ticket_ids })),
  documentos: () => pedir<Documento[]>("/documentos"),
  documento: (id: number) => pedir<Documento>(`/documentos/${id}`),
  cargarDocumento: (archivo: File, reemplazar = false) => {
    const cuerpo = new FormData();
    cuerpo.append("archivo", archivo);
    return pedir<Documento>(`/documentos?reemplazar=${reemplazar}`, { method: "POST", body: cuerpo });
  },
  publicarDocumento: (id: number) => pedir<Documento>(`/documentos/${id}/publicar`, { method: "POST" }),
  eliminarDocumento: (id: number) => pedir<void>(`/documentos/${id}`, { method: "DELETE" }),
};
