import { useState } from "react";

import { api, type Hueco, type ResultadoPrueba } from "./api";
import { EditorDocumento } from "./EditorDocumento";
import { codigoTicket } from "./textos";
import { useCarga } from "./useCarga";

export function Huecos() {
  const { datos, error, recargar } = useCarga(api.huecos);
  // Un hueco cubierto desaparece de la lista, así que su resultado se guarda aquí.
  const [cubiertos, setCubiertos] = useState<ResultadoPrueba[]>([]);

  return (
    <section className="pagina">
      <h1>Huecos de la documentación</h1>
      <p className="entradilla">
        Preguntas parecidas que ningún documento contesta. Escribe lo que falta y vuelve a probarlas: el hueco se cierra
        únicamente si ahora tienen respuesta con respaldo.
      </p>
      {error && (
        <p className="aviso-error" role="alert">
          {error}
        </p>
      )}
      <div role="status">
        {cubiertos.length > 0 && (
          <div className="cubiertos">
            <h2>Huecos cubiertos ahora</h2>
            <ul>
              {cubiertos.map((c) => (
                <li key={c.ticket_id}>
                  <strong>{c.pregunta}</strong> {c.respuesta} <cite>{c.fuente}</cite>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
      {datos?.length === 0 && (
        <p className="vacio">No hay huecos pendientes. Aparecen cuando una pregunta no tiene respaldo.</p>
      )}
      <ul className="lista-huecos">
        {datos?.map((hueco) => (
          <li key={hueco.tickets[0]?.id}>
            <FichaHueco
              hueco={hueco}
              alProbar={(resultados) => {
                setCubiertos((previos) => [...resultados.filter((r) => r.cubierta), ...previos]);
                recargar();
              }}
            />
          </li>
        ))}
      </ul>
    </section>
  );
}

type PropsFicha = { hueco: Hueco; alProbar: (resultados: ResultadoPrueba[]) => void };

function FichaHueco({ hueco, alProbar }: PropsFicha) {
  const [editando, setEditando] = useState(false);
  const [probando, setProbando] = useState(false);
  const [mensaje, setMensaje] = useState<string | null>(null);
  const cantidad = hueco.tickets.length;

  async function probar() {
    setProbando(true);
    setMensaje(null);
    try {
      const resultados = await api.probarHueco(hueco.tickets.slice(0, 20).map((t) => t.id));
      const pendientes = resultados.filter((r) => !r.cubierta).length;
      if (pendientes) setMensaje(`${pendientes} de ${resultados.length} siguen sin respaldo.`);
      alProbar(resultados);
    } catch (e) {
      setMensaje((e as Error).message);
    } finally {
      setProbando(false);
    }
  }

  return (
    <article className="hueco">
      <p className="hueco-cantidad">
        {cantidad} {cantidad === 1 ? "pregunta" : "preguntas"}
      </p>
      <div>
        <h2>{hueco.tema}</h2>
        {cantidad > 1 && (
          <ul className="hueco-preguntas">
            {hueco.tickets.slice(1).map((t) => (
              <li key={t.id}>
                {t.pregunta} <span>{codigoTicket(t.id)}</span>
              </li>
            ))}
          </ul>
        )}
        <div className="acciones">
          <button type="button" className="boton" aria-expanded={editando} onClick={() => setEditando(!editando)}>
            Escribir lo que falta
          </button>
          <button type="button" className="boton boton-suave" disabled={probando} onClick={() => void probar()}>
            {probando ? "Probando" : "Volver a probar"}
          </button>
        </div>
        <p role="status">{mensaje}</p>
        {editando && (
          <EditorDocumento
            alGuardar={(documento) => {
              setEditando(false);
              setMensaje(
                documento.estado === "publicado"
                  ? `«${documento.titulo}» está publicado. Ahora vuelve a probar las preguntas.`
                  : `«${documento.titulo}» quedó en revisión. Apruébalo en Documentos antes de probar.`,
              );
            }}
          />
        )}
      </div>
    </article>
  );
}
