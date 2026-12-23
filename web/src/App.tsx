import { useEffect, useRef, useState } from "react";
import { NavLink, Route, Routes, useLocation } from "react-router";

import { api } from "./api";
import { Chat, type Turno } from "./Chat";
import { Documentos } from "./Documentos";
import { Huecos } from "./Huecos";
import { Tickets } from "./Tickets";
import { useCarga } from "./useCarga";

const PAGINAS = [
  { ruta: "/", nombre: "Preguntar" },
  { ruta: "/tickets", nombre: "Tickets" },
  { ruta: "/huecos", nombre: "Huecos" },
  { ruta: "/documentos", nombre: "Documentos" },
];

export function App() {
  // La conversación vive aquí para no perderse al cambiar de página.
  const [turnos, setTurnos] = useState<Turno[]>([]);
  const { datos: estado } = useCarga(api.estado);
  const { pathname } = useLocation();
  const principal = useRef<HTMLElement>(null);
  const primeraVez = useRef(true);

  useEffect(() => {
    const pagina = PAGINAS.find((p) => p.ruta === pathname);
    document.title = `${pagina?.nombre ?? "Página no encontrada"} · Envíos Manglar`;
    // Al cambiar de página, el lector de pantalla debe empezar por el contenido nuevo.
    if (!primeraVez.current) principal.current?.focus();
    primeraVez.current = false;
  }, [pathname]);

  return (
    <>
      <a className="saltar" href="#contenido">
        Saltar al contenido
      </a>
      <header>
        <div className="cabecera">
          <p className="marca">Envíos Manglar</p>
          <nav aria-label="Principal">
            {PAGINAS.map((p) => (
              <NavLink key={p.ruta} to={p.ruta} end>
                {p.nombre}
              </NavLink>
            ))}
          </nav>
        </div>
        {estado?.generador === "simulado" && (
          <p className="franja-simulado">
            <strong>Modo simulado.</strong> Las respuestas son frases copiadas de los documentos; no las redacta Claude.
          </p>
        )}
      </header>
      <main id="contenido" ref={principal} tabIndex={-1}>
        <Routes>
          <Route path="/" element={<Chat turnos={turnos} setTurnos={setTurnos} />} />
          <Route path="/tickets" element={<Tickets />} />
          <Route path="/huecos" element={<Huecos />} />
          <Route path="/documentos" element={<Documentos />} />
          <Route path="*" element={<h1>Esta página no existe</h1>} />
        </Routes>
      </main>
    </>
  );
}
