"""Adaptador PostgreSQL para propiedades, dominios y canales (mismos puertos que el de Mongo)."""

from __future__ import annotations

from psycopg.types.json import Jsonb
from psycopg_pool import AsyncConnectionPool

from app.modules.properties.domain.models import Canal, Dominio, Propiedad


class PostgresPropiedadRepository:
    def __init__(self, pool: AsyncConnectionPool) -> None:
        self.pool = pool

    async def add(self, propiedad: Propiedad) -> None:
        async with self.pool.connection() as con:
            await con.execute("INSERT INTO propiedades (id, slug, datos) VALUES (%s, %s, %s)",
                              (propiedad.id, propiedad.slug, Jsonb(propiedad.model_dump(mode="json"))))

    async def _una(self, columna: str, valor: str) -> Propiedad | None:
        async with self.pool.connection() as con:
            fila = await (await con.execute(f"SELECT datos FROM propiedades WHERE {columna} = %s", (valor,))).fetchone()
        return Propiedad.model_validate(fila["datos"]) if fila else None

    async def get(self, id: str) -> Propiedad | None:
        return await self._una("id", id)

    async def get_by_slug(self, slug: str) -> Propiedad | None:
        return await self._una("slug", slug)

    async def list(self) -> list[Propiedad]:
        async with self.pool.connection() as con:
            filas = await (await con.execute("SELECT datos FROM propiedades ORDER BY slug")).fetchall()
        return [Propiedad.model_validate(f["datos"]) for f in filas]

    async def update(self, propiedad: Propiedad) -> None:
        async with self.pool.connection() as con:
            await con.execute("UPDATE propiedades SET slug = %s, datos = %s WHERE id = %s",
                              (propiedad.slug, Jsonb(propiedad.model_dump(mode="json")), propiedad.id))


class PostgresDominioRepository:
    def __init__(self, pool: AsyncConnectionPool) -> None:
        self.pool = pool

    @staticmethod
    def _valores(dominio: Dominio) -> tuple:
        datos = dominio.model_dump(mode="json")
        return dominio.propiedad_id, dominio.host, datos["estado"], dominio.creado_en, Jsonb(datos)

    async def _varios(self, sql: str, valores: tuple) -> list[Dominio]:
        async with self.pool.connection() as con:
            filas = await (await con.execute(sql, valores)).fetchall()
        return [Dominio.model_validate(f["datos"]) for f in filas]

    async def add(self, dominio: Dominio) -> None:
        async with self.pool.connection() as con:
            await con.execute("INSERT INTO dominios (propiedad_id, host, estado, creado_en, datos, id) "
                              "VALUES (%s, %s, %s, %s, %s, %s)", (*self._valores(dominio), dominio.id))

    async def get(self, id: str) -> Dominio | None:
        encontrados = await self._varios("SELECT datos FROM dominios WHERE id = %s", (id,))
        return encontrados[0] if encontrados else None

    async def list_by_propiedad(self, propiedad_id: str) -> list[Dominio]:
        return await self._varios("SELECT datos FROM dominios WHERE propiedad_id = %s ORDER BY creado_en",
                                  (propiedad_id,))

    async def get_by_host(self, propiedad_id: str, host: str) -> Dominio | None:
        encontrados = await self._varios(
            "SELECT datos FROM dominios WHERE propiedad_id = %s AND host = %s AND estado <> 'RETIRADO'",
            (propiedad_id, host))
        return encontrados[0] if encontrados else None

    async def update(self, dominio: Dominio) -> None:
        async with self.pool.connection() as con:
            await con.execute("UPDATE dominios SET propiedad_id = %s, host = %s, estado = %s, creado_en = %s, "
                              "datos = %s WHERE id = %s", (*self._valores(dominio), dominio.id))

    async def quitar_canonico(self, propiedad_id: str) -> None:
        async with self.pool.connection() as con:
            await con.execute("UPDATE dominios SET datos = jsonb_set(datos, '{es_canonico}', 'false') "
                              "WHERE propiedad_id = %s", (propiedad_id,))

    async def contar_verificados(self, propiedad_id: str) -> int:
        async with self.pool.connection() as con:
            fila = await (await con.execute(
                "SELECT count(*) AS total FROM dominios WHERE propiedad_id = %s AND estado = 'VERIFICADO'",
                (propiedad_id,))).fetchone()
        return fila["total"]


class PostgresCanalRepository:
    def __init__(self, pool: AsyncConnectionPool) -> None:
        self.pool = pool

    @staticmethod
    def _valores(canal: Canal) -> tuple:
        datos = canal.model_dump(mode="json")
        return canal.propiedad_id, datos["tipo"], canal.clave_publica_hash, canal.creado_en, Jsonb(datos)

    async def _una(self, sql: str, valores: tuple) -> Canal | None:
        async with self.pool.connection() as con:
            fila = await (await con.execute(sql, valores)).fetchone()
        return Canal.model_validate(fila["datos"]) if fila else None

    async def add(self, canal: Canal) -> None:
        async with self.pool.connection() as con:
            await con.execute("INSERT INTO canales_captura (propiedad_id, tipo, clave_publica_hash, creado_en, "
                              "datos, id) VALUES (%s, %s, %s, %s, %s, %s)", (*self._valores(canal), canal.id))

    async def get(self, id: str) -> Canal | None:
        return await self._una("SELECT datos FROM canales_captura WHERE id = %s", (id,))

    async def list_by_propiedad(self, propiedad_id: str) -> list[Canal]:
        async with self.pool.connection() as con:
            filas = await (await con.execute(
                "SELECT datos FROM canales_captura WHERE propiedad_id = %s ORDER BY creado_en", (propiedad_id,))).fetchall()
        return [Canal.model_validate(f["datos"]) for f in filas]

    async def get_by_key_hash(self, clave_hash: str) -> Canal | None:
        return await self._una("SELECT datos FROM canales_captura WHERE clave_publica_hash = %s", (clave_hash,))

    async def get_by_tipo(self, propiedad_id: str, tipo: str) -> Canal | None:
        return await self._una("SELECT datos FROM canales_captura WHERE propiedad_id = %s AND tipo = %s",
                               (propiedad_id, tipo))

    async def update(self, canal: Canal) -> None:
        async with self.pool.connection() as con:
            await con.execute("UPDATE canales_captura SET propiedad_id = %s, tipo = %s, clave_publica_hash = %s, "
                              "creado_en = %s, datos = %s WHERE id = %s", (*self._valores(canal), canal.id))
