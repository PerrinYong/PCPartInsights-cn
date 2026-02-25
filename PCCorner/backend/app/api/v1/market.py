from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from app.schemas.market import MarketArtifactResponse
from app.services.market_loop_service import market_loop_service


router = APIRouter(prefix="/market", tags=["market"])


@router.get("/daily-report", response_model=MarketArtifactResponse)
def get_daily_report(
    day: Optional[str] = Query(default=None, pattern=r"^\d{8}$"),
) -> MarketArtifactResponse:
    artifact = market_loop_service.get_daily_report(day)
    if artifact is None:
        raise HTTPException(status_code=404, detail="daily report not found")
    return MarketArtifactResponse(
        day=str(artifact.get("report_date") or day), artifact=artifact
    )


@router.get("/review-queue", response_model=MarketArtifactResponse)
def get_review_queue(
    day: Optional[str] = Query(default=None, pattern=r"^\d{8}$"),
) -> MarketArtifactResponse:
    artifact = market_loop_service.get_review_queue(day)
    if artifact is None:
        raise HTTPException(status_code=404, detail="review queue not found")
    return MarketArtifactResponse(
        day=str(artifact.get("day") or day), artifact=artifact
    )


@router.get("/mapping", response_model=MarketArtifactResponse)
def get_mapping(
    day: Optional[str] = Query(default=None, pattern=r"^\d{8}$"),
) -> MarketArtifactResponse:
    artifact = market_loop_service.get_mapping(day)
    if artifact is None:
        raise HTTPException(status_code=404, detail="mapping not found")
    return MarketArtifactResponse(
        day=str(artifact.get("day") or day), artifact=artifact
    )
