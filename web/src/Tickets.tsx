import { type FormEvent, useState } from "react";

import { api, type EstadoTicket, type Ticket } from "./api";
import { codigoTicket, ESTADOS, fecha, textoMotivo } from "./textos";
import { useCarga } from "./useCarga";

type Filtro = "pendientes" | "resueltos";

export function Tickets() {
  const { datos, error, recargar } = useCarga(api.tickets);
  const [filtro, setFiltro] = useState<Filtro>("pendientes");

  const pendientes = datos?.filter((t) => t.estado !== "resuelto") ?? [];
  const resueltos = datos?.filter((t) => t.estado === "resuelto") ?? [];
  const visibles = filtro === "pendientes" ? pendientes : resueltos;

  return (
    <section className="pagina">
      <h1>Tickets</h1>
      <p className="entradilla">Preguntas que el asistente no contestó porque les faltaba respaldo.</p>
      {error && (
        <p className="aviso-error" role="alert">
          {error}
        </p>
      )}
      <div className="filtros" role="group" aria-label="Mostrar">
        <button type="button" aria-pressed={filtro === "pendientes"} onClick={() => setFiltro("pendientes")}>
          Pendientes ({pendientes.length})
        </button>
        <button type="button" aria-pressed={filtro === "resueltos"} onClick={() => setFiltro("resueltos")}>
          Resueltos ({resueltos.length})
        </button>
      </div>
      {datos && visibles.length === 0 && (
        <p className="vacio">
          {filtro === "pendientes"
            ? "No hay tickets pendientes. Aparecerán aquí cuando el asistente no encuentre respaldo."
            : "Todavía no hay tickets resueltos."}
        </p>
      )}
      <ul className="lista-tickets">
        {visibles.map((ticket) => (
          <li key={ticket.id}>
            <FichaTicket ticket={ticket} alGuardar={recargar} />
          </li>
        ))}
      </ul>
    </section>
  );
}

function FichaTicket({ ticket, alGuardar }: { ticket: Ticket; alGuardar: () => void }) {
  const [estado, setEstado] = useState<EstadoTicket>(ticket.estado);
  const [nota, setNota] = useState(ticket.nota);
  const [mensaje, setMensaje] = useState<string | null>(null);
  const cambio = estado !== ticket.estado || nota.trim() !== ticket.nota;

  async function guardar(evento: FormEvent) {
    evento.preventDefault();
    try {
      await api.actualizarTicket(ticket.id, estado, nota);
      setMensaje("Cambios guardados.");
      alGuardar();
    } catch (e) {
      setMensaje((e as Error).message);
    }
  }

  return (
    <article className="ticket">
      <header>
        <p className="ticket-codigo">{codigoTicket(ticket.id)}</p>
        <p className={`estado estado-${ticket.estado}`}>{ESTADOS[ticket.estado]}</p>
      </header>
      <h2>{ticket.pregunta}</h2>
      <p className="ticket-datos">
        {textoMotivo(ticket.motivo)}. Creado el {fecha(ticket.creado_en)}
      </p>
      <form onSubmit={guardar}>
        <label>
          Estado
          <select value={estado} onChange={(e) => setEstado(e.target.value as EstadoTicket)}>
            {Object.entries(ESTADOS).map(([valor, texto]) => (
              <option key={valor} value={valor}>
                {texto}
              </option>
            ))}
          </select>
        </label>
        <label className="crece">
          Nota interna
          <input value={nota} maxLength={1000} onChange={(e) => setNota(e.target.value)} />
        </label>
        <button type="submit" className="boton boton-suave" disabled={!cambio}>
          Guardar cambios
        </button>
        <p role="status">{mensaje}</p>
      </form>
    </article>
  );
}
