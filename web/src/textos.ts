import type { EstadoTicket } from "./api";

const MOTIVOS: Record<string, string> = {
  sin_fragmentos_cercanos: "Ningún documento trata este tema",
  sin_respaldo: "No encontré una frase que conteste esta pregunta",
  frase_sin_cita: "Se descartó: una frase no tenía cita",
  cita_inexistente: "Se descartó: la cita no está en el documento",
  cifra_sin_respaldo: "Se descartó: una cifra no aparece en la cita",
  error_del_modelo: "Falla técnica del modelo",
  limite_de_gasto: "Se alcanzó el límite de gasto",
};

export const textoMotivo = (motivo: string) => MOTIVOS[motivo] ?? motivo;

export const ESTADOS: Record<EstadoTicket, string> = {
  abierto: "Abierto",
  en_curso: "En curso",
  resuelto: "Resuelto",
};

export const codigoTicket = (id: number) => `T-${String(id).padStart(4, "0")}`;

const FECHA = new Intl.DateTimeFormat("es-EC", { dateStyle: "medium", timeStyle: "short" });
export const fecha = (iso: string) => FECHA.format(new Date(iso));
