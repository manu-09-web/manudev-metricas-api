"""Conexión a PostgreSQL (Neon) para STORAGE=postgres.

Cada entidad se guarda en su tabla como JSONB (`datos`), más las columnas por las que se busca.
Así los modelos del dominio no cambian: se guardan y se leen igual que en Mongo."""

from __future__ import annotations

from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

ESQUEMA = """
CREATE TABLE IF NOT EXISTS propiedades (
    id    TEXT PRIMARY KEY,
    slug  TEXT NOT NULL UNIQUE,
    datos JSONB NOT NULL
);
CREATE TABLE IF NOT EXISTS dominios (
    id           TEXT PRIMARY KEY,
    propiedad_id TEXT NOT NULL,
    host         TEXT NOT NULL,
    estado       TEXT NOT NULL,
    creado_en    TIMESTAMPTZ NOT NULL,
    datos        JSONB NOT NULL
);
CREATE INDEX IF NOT EXISTS dominios_por_propiedad ON dominios (propiedad_id, host);
CREATE TABLE IF NOT EXISTS canales_captura (
    id                 TEXT PRIMARY KEY,
    propiedad_id       TEXT NOT NULL,
    tipo               TEXT NOT NULL,
    clave_publica_hash TEXT UNIQUE,
    creado_en          TIMESTAMPTZ NOT NULL,
    datos              JSONB NOT NULL
);
CREATE TABLE IF NOT EXISTS eventos_navegacion (
    id_evento    TEXT PRIMARY KEY,
    propiedad_id TEXT NOT NULL,
    ocurrio_en   TIMESTAMPTZ NOT NULL,
    ruta_patron  TEXT NOT NULL,
    datos        JSONB NOT NULL
);
CREATE INDEX IF NOT EXISTS eventos_por_fecha ON eventos_navegacion (propiedad_id, ocurrio_en);
"""


async def abrir_pool(url: str) -> AsyncConnectionPool:
    # Neon cierra las conexiones quietas: check revisa cada una antes de prestarla y cambia las muertas
    pool = AsyncConnectionPool(url, kwargs={"row_factory": dict_row}, min_size=1, max_size=5, max_idle=60,
                               check=AsyncConnectionPool.check_connection, open=False)
    await pool.open()
    async with pool.connection() as con:
        await con.execute(ESQUEMA)
    return pool
