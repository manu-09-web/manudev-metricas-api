"""Ruta REST: métricas reales de una entrada del blog de manu.dev."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Query, Request
from pydantic import BaseModel

router = APIRouter(prefix="/documents", tags=["documents-metrics"])

SITIO_BLOG = "blog-manudev"
# Cómo se ve la dirección de una entrada en el blog de Astro
RUTA_ENTRADA = "/blog/{slug}"


class MetricasDeEntrada(BaseModel):
    document_id: str
    sitio: str
    ruta: str
    desde: datetime
    hasta: datetime
    views_total: int
    sesiones: int
    unique_visitors: int


@router.get("/{document_id}/metrics", response_model=MetricasDeEntrada)
async def get_document_metrics(
    document_id: str,
    request: Request,
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
) -> MetricasDeEntrada:
    # document_id es el slug de la entrada en el CMS (por ejemplo, kotlin-compose)
    hasta = date_to or datetime.now(timezone.utc)
    desde = date_from or hasta - timedelta(days=30)
    ruta = RUTA_ENTRADA.format(slug=document_id)

    container = request.app.state.container
    trafico = await container.trafico_service.trafico(
        sitio_slug=SITIO_BLOG, desde=desde, hasta=hasta, ruta=ruta
    )
    return MetricasDeEntrada(
        document_id=document_id,
        sitio=SITIO_BLOG,
        ruta=ruta,
        desde=desde,
        hasta=hasta,
        views_total=trafico.pageviews,
        sesiones=trafico.sesiones,
        unique_visitors=trafico.visitantes_unicos_estimados,
    )