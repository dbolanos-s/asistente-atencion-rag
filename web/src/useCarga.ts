import { useCallback, useEffect, useState } from "react";

/** Carga datos al montar y permite volver a pedirlos. Ignora respuestas que llegan tarde. */
export function useCarga<T>(pedir: () => Promise<T>) {
  const [datos, setDatos] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [vuelta, setVuelta] = useState(0);

  useEffect(() => {
    let vigente = true;
    pedir().then(
      (nuevos) => {
        if (!vigente) return;
        setDatos(nuevos);
        setError(null);
      },
      (e: Error) => vigente && setError(e.message),
    );
    return () => {
      vigente = false;
    };
  }, [pedir, vuelta]);

  const recargar = useCallback(() => setVuelta((v) => v + 1), []);
  return { datos, error, recargar };
}
