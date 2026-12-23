import { useId, useState } from "react";

import type { Evidencia, Frase } from "./api";

/** Las frases a un lado y, al otro, la sección original con el pasaje resaltado. */
export function RespuestaConEvidencia({ frases }: { frases: Frase[] }) {
  const [activa, setActiva] = useState(0);
  const id = useId();
  const frase = frases[activa];

  return (
    <div className="respuesta">
      <div className="respuesta-texto">
        <p>
          {frases.map((f, i) => (
            <span key={i}>
              {/* Un <button> no puede partirse entre líneas como el texto; un span con rol sí. */}
              <span
                role="button"
                tabIndex={0}
                className="frase"
                aria-pressed={i === activa}
                aria-controls={id}
                onClick={() => setActiva(i)}
                onKeyDown={(e) => {
                  if (e.key !== "Enter" && e.key !== " ") return;
                  e.preventDefault();
                  setActiva(i);
                }}
              >
                {f.texto}
              </span>{" "}
            </span>
          ))}
        </p>
        {frases.length > 1 && <p className="respuesta-ayuda">Toca una frase para ver su respaldo.</p>}
      </div>
      <div id={id} className="evidencias">
        {agrupar(frase?.evidencias ?? []).map((grupo) => (
          <figure className="hoja" key={grupo.evidencia.fragmento_id}>
            <figcaption>
              <span>{grupo.evidencia.documento}</span>
              <strong>{grupo.evidencia.seccion}</strong>
            </figcaption>
            <blockquote>
              <TextoResaltado texto={grupo.evidencia.texto} citas={grupo.citas} />
            </blockquote>
          </figure>
        ))}
      </div>
    </div>
  );
}

/** Dos citas de la misma sección se muestran en una sola hoja. */
export function agrupar(evidencias: Evidencia[]) {
  const grupos = new Map<number, { evidencia: Evidencia; citas: string[] }>();
  for (const evidencia of evidencias) {
    const grupo = grupos.get(evidencia.fragmento_id);
    if (grupo) grupo.citas.push(evidencia.cita);
    else grupos.set(evidencia.fragmento_id, { evidencia, citas: [evidencia.cita] });
  }
  return [...grupos.values()];
}

/** Parte el texto en tramos marcados y sin marcar. Une las citas que se solapan. */
export function tramos(texto: string, citas: string[]) {
  const rangos = citas
    .map((cita) => ({ desde: texto.indexOf(cita), largo: cita.length }))
    .filter((r) => r.desde >= 0 && r.largo > 0)
    .sort((a, b) => a.desde - b.desde);

  const partes: { texto: string; marcado: boolean }[] = [];
  let posicion = 0;
  for (const { desde, largo } of rangos) {
    const hasta = desde + largo;
    if (hasta <= posicion) continue;
    if (desde > posicion) partes.push({ texto: texto.slice(posicion, desde), marcado: false });
    partes.push({ texto: texto.slice(Math.max(desde, posicion), hasta), marcado: true });
    posicion = hasta;
  }
  if (posicion < texto.length) partes.push({ texto: texto.slice(posicion), marcado: false });
  return partes;
}

function TextoResaltado({ texto, citas }: { texto: string; citas: string[] }) {
  return tramos(texto, citas).map((parte, i) =>
    parte.marcado ? <mark key={i}>{parte.texto}</mark> : <span key={i}>{parte.texto}</span>,
  );
}
