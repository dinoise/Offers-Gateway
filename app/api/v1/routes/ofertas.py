"""
Ofertas API endpoints with RBAC.

Row-Level Security (RLS) is applied to all endpoints.
"""

from typing import List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.core.rbac import RBACFilter, extract_rbac_filters
from app.core.logging import get_logger
from app.models import Oferta

logger = get_logger(__name__)

router = APIRouter()


@router.get("/ofertas")
async def get_ofertas(
    etapa: str | None = Query(None, description="Filter by etapa"),
    estatus: str | None = Query(None, description="Filter by estatus"),
    limit: int = Query(100, ge=1, le=1000, description="Max results"),
    rbac_filters: dict = Depends(extract_rbac_filters),
    db: AsyncSession = Depends(get_db)
):
    """
    Get ofertas with RLS filtering.
    
    Access is automatically restricted based on user's role:
    - Level 1-2: All ofertas
    - Level 3-4: Regional ofertas
    - Level 5-6: Supervised branches
    - Level 7: Functional area
    - Level 8-9: Only own ofertas
    """
    user = rbac_filters.get('username', 'unknown')
    level = rbac_filters.get('hierarchy_level', 9)
    
    logger.info(f"GET /ofertas: user={user}, level={level}, etapa={etapa}, estatus={estatus}")
    
    # Build base query
    stmt = select(Oferta)
    
    # Apply user filters
    if etapa:
        stmt = stmt.where(Oferta.etapa == etapa)
    if estatus:
        stmt = stmt.where(Oferta.estatus == estatus)
    
    # Apply RBAC filters (Row-Level Security)
    rbac = RBACFilter(rbac_filters)
    stmt = rbac.apply_to_ofertas_query(stmt)
    
    # Apply limit
    stmt = stmt.limit(limit)
    
    # Execute query
    result = await db.execute(stmt)
    ofertas = result.scalars().all()
    
    logger.info(
        f"✅ Returned {len(ofertas)} ofertas for {user} "
        f"(level {level}, filter: {rbac.get_filter_summary()['filter_type']})"
    )
    
    # Convert to dict (simplified - you'd use Pydantic schemas in production)
    ofertas_data = [
        {
            'id_oferta': o.id_oferta,
            'etapa': o.etapa,
            'estatus': o.estatus,
            'fecha_hora': o.fecha_hora.isoformat() if o.fecha_hora else None,
            'fk_persona': o.fk_persona,
            'fk_usuario_creacion': o.fk_usuario_creacion,
            'precio_moto': float(o.precio_moto) if o.precio_moto else None,
            'monto_financiar': float(o.monto_financiar) if o.monto_financiar else None,
        }
        for o in ofertas
    ]
    
    return {
        "status": "success",
        "count": len(ofertas_data),
        "data": ofertas_data,
        "filters_applied": rbac.get_filter_summary()
    }


@router.get("/ofertas/{id_oferta}")
async def get_oferta_detail(
    id_oferta: int,
    rbac_filters: dict = Depends(extract_rbac_filters),
    db: AsyncSession = Depends(get_db)
):
    """
    Get detailed information about a specific oferta.
    
    RLS is applied - user can only see ofertas they have access to.
    """
    user = rbac_filters.get('username', 'unknown')
    level = rbac_filters.get('hierarchy_level', 9)
    
    logger.info(f"GET /ofertas/{id_oferta}: user={user}, level={level}")
    
    # Build query
    stmt = select(Oferta).where(Oferta.id_oferta == id_oferta)
    
    # Apply RBAC filters
    rbac = RBACFilter(rbac_filters)
    stmt = rbac.apply_to_ofertas_query(stmt)
    
    # Execute
    result = await db.execute(stmt)
    oferta = result.scalar_one_or_none()
    
    if not oferta:
        logger.warning(f"❌ Oferta {id_oferta} not found or access denied for {user}")
        return {
            "status": "error",
            "message": "Oferta no encontrada o no tienes permiso para verla"
        }
    
    logger.info(f"✅ Oferta {id_oferta} returned for {user}")
    
    return {
        "status": "success",
        "data": {
            'id_oferta': oferta.id_oferta,
            'etapa': oferta.etapa,
            'estatus': oferta.estatus,
            'fecha_hora': oferta.fecha_hora.isoformat() if oferta.fecha_hora else None,
            'fk_persona': oferta.fk_persona,
            'fk_usuario_creacion': oferta.fk_usuario_creacion,
            'numero_promotor': oferta.numero_promotor,
            'modelo_moto': oferta.modelo_moto,
            'marca_moto': oferta.marca_moto,
            'precio_moto': float(oferta.precio_moto) if oferta.precio_moto else None,
            'enganche': float(oferta.enganche) if oferta.enganche else None,
            'monto_financiar': float(oferta.monto_financiar) if oferta.monto_financiar else None,
            'semanas': oferta.semanas,
        }
    }


@router.get("/ofertas/stats/by-etapa")
async def get_ofertas_stats_by_etapa(
    rbac_filters: dict = Depends(extract_rbac_filters),
    db: AsyncSession = Depends(get_db)
):
    """
    Get statistics of ofertas grouped by etapa.
    
    RLS is applied - stats only include ofertas user has access to.
    """
    user = rbac_filters.get('username', 'unknown')
    level = rbac_filters.get('hierarchy_level', 9)
    
    logger.info(f"GET /ofertas/stats/by-etapa: user={user}, level={level}")
    
    # Build query with grouping
    stmt = (
        select(Oferta.etapa, func.count(Oferta.id_oferta).label('count'))
        .group_by(Oferta.etapa)
    )
    
    # Apply RBAC filters
    rbac = RBACFilter(rbac_filters)
    stmt = rbac.apply_to_ofertas_query(stmt)
    
    # Execute
    result = await db.execute(stmt)
    stats = result.all()
    
    # Format results
    stats_dict = {row.etapa or 'Sin etapa': row.count for row in stats}
    total = sum(stats_dict.values())
    
    logger.info(f"✅ Stats returned for {user}: {total} ofertas across {len(stats_dict)} etapas")
    
    return {
        "status": "success",
        "stats": stats_dict,
        "total": total,
        "filters_applied": rbac.get_filter_summary()
    }
