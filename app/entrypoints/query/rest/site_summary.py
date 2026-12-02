"""Ruta REST: resumen de visitas de un sitio completo para el dashboard del panel de manu.dev."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Query, Request

router = APIRouter(prefix="/sites", tags=["sites-summary"])


@router.get("/{sitio_slug}/summary")
async def resumen_del_sitio(sitio_slug: str, request: Request, days: int = Query(30, ge=1, le=365)) -> dict:
    hasta = datetime.now(timezone.utc)
    desde = hasta - timedelta(days=days)
    container = request.app.state.container
    # Reusa el mismo servicio de tráfico que la consulta GraphQL `trafico`
    trafico = await container.trafico_service.trafico(sitio_slug=sitio_slug, desde=desde, hasta=hasta)
    return {
        "sitio": sitio_slug,
        "desde": desde,
        "hasta": hasta,
        "pageviews": trafico.pageviews,
        "sesiones": trafico.sesiones,
        "visitantes": trafico.visitantes_unicos_estimados,
        "por_dia": [{"dia": p.cubo.date().isoformat(), "pageviews": p.pageviews} for p in trafico.serie],
        "por_ruta": [{"ruta": f.clave, "pageviews": f.valor} for f in trafico.por_ruta],
        "por_referrer": [{"origen": f.clave, "pageviews": f.valor} for f in trafico.por_referrer],
    }
