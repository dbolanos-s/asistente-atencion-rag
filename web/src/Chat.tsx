import { type Dispatch, type FormEvent, type SetStateAction, useEffect, useId, useRef, useState } from "react";

import { api, type Respuesta } from "./api";
import { RespuestaConEvidencia } from "./RespuestaConEvidencia";
import { codigoTicket, textoMotivo } from "./textos";

export type Turno = { clave: number; pregunta: string; respuesta?: Respuesta; error?: string };

const EJEMPLOS = [
  "¿Cuánto cuesta un envío a Galápagos?",
  "¿Hasta cuándo se puede cancelar un envío?",
  "¿Cuánto tarda la entrega estándar?",
  "¿Hacen envíos a Colombia?",
];

type Props = { turnos: Turno[]; setTurnos: Dispatch<SetStateAction<Turno[]>> };

export function Chat({ turnos, setTurnos }: Props) {
  const [texto, setTexto] = useState("");
  const [ocupado, setOcupado] = useState(false);
  const campo = useRef<HTMLTextAreaElement>(null);
  const ultimo = useRef<HTMLLIElement>(null);
  const id = useId();

  useEffect(() => {
    ultimo.current?.scrollIntoView?.({ block: "start" });
  }, [turnos.length, ocupado]);

  async function preguntar(pregunta: string) {
    pregunta = pregunta.trim();
    if (pregunta.length < 3 || ocupado) return;
    const clave = Date.now();
    const completar = (cambio: Partial<Turno>) =>
      setTurnos((lista) => lista.map((t) => (t.clave === clave ? { ...t, ...cambio } : t)));

    setTurnos((lista) => [...lista, { clave, pregunta }]);
    setTexto("");
    setOcupado(true);
    try {
      const respuesta = await api.preguntar(pregunta);
      // Se muestra la pregunta tal como quedó guardada: sin los datos personales.
      completar({ respuesta, pregunta: respuesta.pregunta });
    } catch (e) {
      completar({ error: (e as Error).message });
      setTexto(pregunta);
    } finally {
      setOcupado(false);
      campo.current?.focus();
    }
  }

  function enviar(evento: FormEvent) {
    evento.preventDefault();
    void preguntar(texto);
  }

  return (
    <div className="chat">
      {turnos.length === 0 ? (
        <section className="bienvenida">
          <div>
            <h1>Pregunta por tu envío y mira dónde está escrita la respuesta</h1>
            <p>
              Cada frase abre el párrafo del documento que la respalda. Si no está escrito, no lo inventamos: tu
              pregunta pasa a una persona.
            </p>
          </div>
          <div>
            <h2>Prueba con una de estas</h2>
            <ul className="ejemplos">
              {EJEMPLOS.map((ejemplo) => (
                <li key={ejemplo}>
                  <button type="button" onClick={() => void preguntar(ejemplo)}>
                    {ejemplo}
                  </button>
                </li>
              ))}
            </ul>
          </div>
        </section>
      ) : (
        <>
          <h1 className="solo-lector">Conversación</h1>
          <ol className="turnos">
            {turnos.map((turno, i) => (
              <li key={turno.clave} ref={i === turnos.length - 1 ? ultimo : undefined}>
                <h2 className="pregunta">{turno.pregunta}</h2>
                <ContenidoTurno turno={turno} />
              </li>
            ))}
          </ol>
        </>
      )}

      <p className="solo-lector" role="status">
        {anuncio(turnos.at(-1))}
      </p>

      <form className="entrada" onSubmit={enviar}>
        <label htmlFor={id}>Tu pregunta</label>
        <div>
          <textarea
            id={id}
            ref={campo}
            rows={2}
            maxLength={500}
            value={texto}
            aria-describedby={`${id}-ayuda`}
            onChange={(e) => setTexto(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) enviar(e);
            }}
          />
          <button type="submit" className="boton" disabled={ocupado || texto.trim().length < 3}>
            {ocupado ? "Buscando" : "Preguntar"}
          </button>
        </div>
        <p id={`${id}-ayuda`}>No escribas tu cédula, tarjeta ni contraseñas. Datos ficticios.</p>
      </form>
    </div>
  );
}

function anuncio(turno?: Turno): string {
  if (!turno) return "";
  if (turno.error) return turno.error;
  if (!turno.respuesta) return "Buscando en los documentos";
  if (turno.respuesta.respondida) return turno.respuesta.frases.map((f) => f.texto).join(" ");
  return `Sin respaldo en los documentos. Se creó el ticket ${codigoTicket(turno.respuesta.ticket_id ?? 0)}.`;
}

function ContenidoTurno({ turno }: { turno: Turno }) {
  if (turno.error) return <p className="aviso-error">{turno.error} Tu pregunta sigue en el cuadro de texto.</p>;
  if (!turno.respuesta) return <p className="buscando">Buscando en los documentos…</p>;
  if (turno.respuesta.respondida) return <RespuestaConEvidencia frases={turno.respuesta.frases} />;
  return (
    <div className="derivada">
      <p className="derivada-codigo">{codigoTicket(turno.respuesta.ticket_id ?? 0)}</p>
      <div>
        <p>
          <strong>No tengo respaldo para contestar esto, así que lo pasé a una persona.</strong>
        </p>
        <p>Guarda ese código. El equipo responde en un máximo de 1 día hábil.</p>
        <p className="derivada-motivo">Motivo: {textoMotivo(turno.respuesta.motivo ?? "")}.</p>
      </div>
    </div>
  );
}
