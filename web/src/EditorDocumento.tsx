import { type FormEvent, useState } from "react";

import { api, type Documento } from "./api";

type Props = { seccionInicial?: string; alGuardar: (documento: Documento) => void };

/** Escribe un documento corto con el mismo formato que los archivos cargados. */
export function EditorDocumento({ seccionInicial = "", alGuardar }: Props) {
  const [titulo, setTitulo] = useState("");
  const [seccion, setSeccion] = useState(seccionInicial);
  const [texto, setTexto] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [guardando, setGuardando] = useState(false);

  async function guardar(evento: FormEvent) {
    evento.preventDefault();
    setGuardando(true);
    setError(null);
    const contenido = `# ${titulo.trim()}\n\n## ${seccion.trim()}\n${texto.trim()}\n`;
    try {
      const documento = await api.cargarDocumento(new File([contenido], `${titulo.trim()}.md`));
      setTitulo("");
      setSeccion("");
      setTexto("");
      alGuardar(documento);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setGuardando(false);
    }
  }

  return (
    <form className="editor" onSubmit={guardar}>
      <label>
        Título del documento
        <input required maxLength={80} value={titulo} onChange={(e) => setTitulo(e.target.value)} />
      </label>
      <label>
        Sección
        <input required maxLength={120} value={seccion} onChange={(e) => setSeccion(e.target.value)} />
      </label>
      <label>
        Texto aprobado por la empresa
        <textarea required rows={5} value={texto} onChange={(e) => setTexto(e.target.value)} />
      </label>
      {error && (
        <p className="aviso-error" role="alert">
          {error}
        </p>
      )}
      <button type="submit" className="boton" disabled={guardando}>
        {guardando ? "Guardando" : "Guardar documento"}
      </button>
    </form>
  );
}
