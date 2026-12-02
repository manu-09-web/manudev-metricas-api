"""Arranque local en Windows: psycopg en modo async necesita el SelectorEventLoop.
Uso: python run.py   (en Vercel no se usa)"""
import asyncio
import os

import uvicorn


def main() -> None:
    port = int(os.getenv("PORT", "8002"))
    server = uvicorn.Server(uvicorn.Config("app.main:app", host="127.0.0.1", port=port))
    asyncio.run(server.serve(), loop_factory=asyncio.SelectorEventLoop)


if __name__ == "__main__":
    main()
