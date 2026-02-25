from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from app.schemas.parts import (
    PartDetailResponse,
    PartListResponse,
    PartPriceHistoryResponse,
    PartSummary,
)
from app.services.product_catalog_service import catalog_service
from app.services.price_service import price_service


router = APIRouter(prefix="/parts", tags=["parts"])


@router.get("", response_model=PartListResponse)
def list_parts(
    category: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
) -> PartListResponse:
    records, total = catalog_service.list_parts(
        category=category, q=q, page=page, page_size=page_size
    )
    items = [
        PartSummary(
            opendb_id=r.get("opendb_id", ""),
            source_layer=r.get("source_layer", ""),
            category=r.get("category", ""),
            name=r.get("name", ""),
            manufacturer=r.get("manufacturer"),
            series=r.get("series"),
            variant=r.get("variant"),
        )
        for r in records
    ]
    return PartListResponse(items=items, page=page, page_size=page_size, total=total)


@router.get("/{product_id}", response_model=PartDetailResponse)
def get_part(product_id: str) -> PartDetailResponse:
    rec = catalog_service.get_part(product_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="part not found")

    summary = PartSummary(
        opendb_id=rec.get("opendb_id", ""),
        source_layer=rec.get("source_layer", ""),
        category=rec.get("category", ""),
        name=rec.get("name", ""),
        manufacturer=rec.get("manufacturer"),
        series=rec.get("series"),
        variant=rec.get("variant"),
    )
    return PartDetailResponse(
        part=summary,
        part_numbers=rec.get("part_numbers", []) or [],
        path=rec.get("path", ""),
    )


@router.get("/{product_id}/price-history", response_model=PartPriceHistoryResponse)
def get_part_price_history(
    product_id: str,
    days: int = Query(default=30, ge=1, le=180),
) -> PartPriceHistoryResponse:
    rec = catalog_service.get_part(product_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="part not found")

    history = price_service.part_price_history(product_id=product_id, days=days)
    return PartPriceHistoryResponse(
        product_id=str(history.get("product_id") or product_id),
        days=int(history.get("days") or days),
        points=history.get("points", []),
    )
