-- Se ejecuta al iniciar. Todo es idempotente: repetirlo no cambia nada.
CREATE EXTENSION IF NOT EXISTS vector;

-- Guarda con qué modelo se calcularon los vectores: mezclar dos modelos daría distancias sin sentido.
CREATE TABLE IF NOT EXISTS ajustes (
    clave text PRIMARY KEY,
    valor text NOT NULL
);

CREATE TABLE IF NOT EXISTS documentos (
    id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nombre         text NOT NULL UNIQUE,
    titulo         text NOT NULL,
    contenido      text NOT NULL,
    huella         text NOT NULL,
    estado         text NOT NULL CHECK (estado IN ('publicado', 'en_revision')),
    avisos         text[] NOT NULL DEFAULT '{}',
    actualizado_en timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS fragmentos (
    id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    documento_id bigint NOT NULL REFERENCES documentos (id) ON DELETE CASCADE,
    seccion      text NOT NULL,
    orden        int  NOT NULL,
    texto        text NOT NULL,
    embedding    vector(384) NOT NULL,
    palabras     tsvector GENERATED ALWAYS AS (to_tsvector('spanish', seccion || ' ' || texto)) STORED,
    UNIQUE (documento_id, orden)
);

CREATE TABLE IF NOT EXISTS consultas (
    id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    pregunta        text NOT NULL,
    origen          text NOT NULL CHECK (origen IN ('chat', 'reprueba', 'evaluacion')),
    resultado       text NOT NULL CHECK (resultado IN ('respondida', 'derivada')),
    motivo          text,
    respuesta       jsonb,
    recuperados     jsonb NOT NULL,
    similitud       real,
    generador       text NOT NULL,
    modelo          text,
    tokens_entrada  int NOT NULL DEFAULT 0,
    tokens_salida   int NOT NULL DEFAULT 0,
    costo_usd       numeric(10, 6) NOT NULL DEFAULT 0,
    ms_busqueda     int NOT NULL,
    ms_generacion   int NOT NULL DEFAULT 0,
    creado_en       timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS tickets (
    id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    consulta_id    bigint NOT NULL REFERENCES consultas (id),
    pregunta       text NOT NULL,
    motivo         text NOT NULL,
    embedding      vector(384) NOT NULL,
    estado         text NOT NULL DEFAULT 'abierto' CHECK (estado IN ('abierto', 'en_curso', 'resuelto')),
    nota           text NOT NULL DEFAULT '',
    creado_en      timestamptz NOT NULL DEFAULT now(),
    actualizado_en timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS tickets_por_estado ON tickets (estado, creado_en DESC);
