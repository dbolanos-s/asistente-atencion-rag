import { type ChangeEvent, useState } from "react";

import { api, type Documento, ErrorApi } from "./api";
import { EditorDocumento } from "./EditorDocumento";
import { useCarga } from "./useCarga";

export function Documentos() {
  const { datos, error, recargar } = useCarga(api.documentos);
  const [mensaje, setMensaje] = useState<{ texto: string; error?: boolean } | null>(null);
  const [repetido, setRepetido] = useState<File | null>(null);
  const [escribiendo, setEscribiendo] = useState(false);

  function informar(documento: Documento) {
    setMensaje({
      texto:
        documento.estado === "publicado"
          ? `«${documento.titulo}» está publicado, con ${documento.fragmentos} secciones buscables.`
          : `«${documento.titulo}» quedó en revisión porque contiene frases que parecen órdenes para el asistente.`,
    });
    recargar();
  }

  async function cargar(archivo: File, reemplazar = false) {
    setRepetido(null);
    setMensaje({ texto: `Cargando ${archivo.name}…` });
    try {
      informar(await api.cargarDocumento(archivo, reemplazar));
    } catch (e) {
      setMensaje({ texto: (e as Error).message, error: true });
      if (e instanceof ErrorApi && e.codigo === 409) setRepetido(archivo);
    }
  }

  async function ejecutar(accion: () => Promise<unknown>, exito: string) {
    try {
      await accion();
      setMensaje({ texto: exito });
      recargar();
    } catch (e) {
      setMensaje({ texto: (e as Error).message, error: true });
    }
  }

  return (
    <section className="pagina">
      <h1>Documentos</h1>
      <p className="entradilla">El asistente solo puede contestar con lo que está publicado aquí.</p>
      {error && (
        <p className="aviso-error" role="alert">
          {error}
        </p>
      )}

      <div className="carga">
        <label className="boton">
          Cargar archivo
          <input
            type="file"
            accept=".md,.txt"
            onChange={(e: ChangeEvent<HTMLInputElement>) => {
              const archivo = e.target.files?.[0];
              e.target.value = ""; // permite volver a elegir el mismo archivo
              if (archivo) void cargar(archivo);
            }}
          />
        </label>
        <button
          type="button"
          className="boton boton-suave"
          aria-expanded={escribiendo}
          onClick={() => setEscribiendo(!escribiendo)}
        >
          Escribir uno
        </button>
        <p>Archivos .md o .txt de hasta 200 KB, con «# Título» y «## Sección».</p>
      </div>
      <div role="status">
        {mensaje && (
          <p className={mensaje.error ? "aviso-error" : "aviso"}>
            {mensaje.texto}{" "}
            {repetido && (
              <button type="button" className="enlace" onClick={() => void cargar(repetido, true)}>
                Reemplazar el que existe
              </button>
            )}
          </p>
        )}
      </div>
      {escribiendo && (
        <EditorDocumento
          alGuardar={(documento) => {
            setEscribiendo(false);
            informar(documento);
          }}
        />
      )}

      <ul className="lista-documentos">
        {datos?.map((documento) => (
          <li key={documento.id}>
            <FichaDocumento
              documento={documento}
              alPublicar={() =>
                ejecutar(() => api.publicarDocumento(documento.id), `«${documento.titulo}» está publicado.`)
              }
              alEliminar={() =>
                ejecutar(() => api.eliminarDocumento(documento.id), `«${documento.titulo}» se eliminó.`)
              }
            />
          </li>
        ))}
      </ul>
    </section>
  );
}

type PropsFicha = { documento: Documento; alPublicar: () => void; alEliminar: () => void };

function FichaDocumento({ documento, alPublicar, alEliminar }: PropsFicha) {
  const [contenido, setContenido] = useState<string | null>(null);
  const [confirmando, setConfirmando] = useState(false);
  const enRevision = documento.estado === "en_revision";

  async function alternar() {
    if (contenido !== null) return setContenido(null);
    try {
      setContenido((await api.documento(documento.id)).contenido ?? "");
    } catch (e) {
      setContenido((e as Error).message);
    }
  }

  return (
    <article className={enRevision ? "documento documento-revision" : "documento"}>
      <div className="documento-fila">
        <h2>{documento.titulo}</h2>
        <p>
          {enRevision
            ? "En revisión"
            : `${documento.fragmentos} ${documento.fragmentos === 1 ? "sección" : "secciones"}`}
        </p>
        <div className="acciones">
          <button type="button" className="enlace" aria-expanded={contenido !== null} onClick={() => void alternar()}>
            {contenido === null ? "Leer" : "Cerrar"}
            <span className="solo-lector"> {documento.titulo}</span>
          </button>
          {confirmando ? (
            <>
              <button type="button" className="enlace enlace-peligro" autoFocus onClick={alEliminar}>
                Sí, eliminar
              </button>
              <button type="button" className="enlace" onClick={() => setConfirmando(false)}>
                Conservar
              </button>
            </>
          ) : (
            <button type="button" className="enlace" onClick={() => setConfirmando(true)}>
              Eliminar<span className="solo-lector"> {documento.titulo}</span>
            </button>
          )}
        </div>
      </div>
      {enRevision && (
        <div className="revision">
          <p>El asistente no lo usa todavía. Motivos:</p>
          <ul>
            {documento.avisos.map((aviso) => (
              <li key={aviso}>{aviso}</li>
            ))}
          </ul>
          <button type="button" className="boton boton-suave" onClick={alPublicar}>
            Lo leí, publicar
          </button>
        </div>
      )}
      {contenido !== null && <pre>{contenido}</pre>}
    </article>
  );
}
