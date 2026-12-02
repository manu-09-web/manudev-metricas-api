"""Adaptador PostgreSQL para eventos de navegación (mismo puerto que el de Mongo)."""

from __future__ import annotations

from datetime import datetime

from psycopg.types.json import Jsonb
from psycopg_pool import AsyncConnectionPool

from app.modules.navigation.domain.models import EventoNavegacion


class PostgresEventoRepository:
    def __init__(self, pool: AsyncConnectionPool) -> None:
        self.pool = pool

    async def add_many(self, eventos: list[EventoNavegacion]) -> tuple[int, int]:
        insertados = 0
        async with self.pool.connection() as con:
            for evento in eventos:
                # ON CONFLICT DO NOTHING: si el beacon reenvía el mismo evento, se cuenta como duplicado
                resultado = await con.execute(
                    "INSERT INTO eventos_navegacion (id_evento, propiedad_id, ocurrio_en, ruta_patron, datos) "
                    "VALUES (%s, %s, %s, %s, %s) ON CONFLICT (id_evento) DO NOTHING",
                    (evento.id_evento, evento.propiedad_id, evento.ocurrio_en, evento.ruta_patron,
                     Jsonb(evento.model_dump(mode="json"))))
                insertados += resultado.rowcount
        return insertados, len(eventos) - insertados

    async def list(self, propiedad_id: str, desde: datetime, hasta: datetime,
                   ruta: str | None = None) -> list[EventoNavegacion]:
        sql = ("SELECT datos FROM eventos_navegacion "
               "WHERE propiedad_id = %s AND ocurrio_en >= %s AND ocurrio_en <= %s")
        valores: list = [propiedad_id, desde, hasta]
        if ruta:
            sql += " AND ruta_patron = %s"
            valores.append(ruta)
        async with self.pool.connection() as con:
            filas = await (await con.execute(sql + " ORDER BY ocurrio_en", valores)).fetchall()
        return [EventoNavegacion.model_validate(f["datos"]) for f in filas]

    async def ultimo(self, propiedad_id: str) -> EventoNavegacion | None:
        async with self.pool.connection() as con:
            fila = await (await con.execute(
                "SELECT datos FROM eventos_navegacion WHERE propiedad_id = %s ORDER BY ocurrio_en DESC LIMIT 1",
                (propiedad_id,))).fetchone()
        return EventoNavegacion.model_validate(fila["datos"]) if fila else None
