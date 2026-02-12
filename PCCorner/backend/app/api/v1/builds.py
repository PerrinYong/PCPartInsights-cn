from fastapi import APIRouter, HTTPException

from app.schemas.builds import (
    AddBuildItemRequest,
    BuildPricesResponse,
    BuildState,
    CompatibilityIssue,
    CompatibilityResponse,
    CreateBuildRequest,
)
from app.services.build_service import build_service


router = APIRouter(prefix="/builds", tags=["builds"])


@router.post("", response_model=BuildState)
def create_build(_: CreateBuildRequest) -> BuildState:
    build_id = build_service.create_build()
    return BuildState(build_id=build_id, items={})


@router.get("/{build_id}", response_model=BuildState)
def get_build(build_id: str) -> BuildState:
    build = build_service.get_build(build_id)
    if build is None:
        raise HTTPException(status_code=404, detail="build not found")
    return BuildState(build_id=build_id, items=build)


@router.post("/{build_id}/items", response_model=BuildState)
def add_build_item(build_id: str, body: AddBuildItemRequest) -> BuildState:
    build = build_service.add_or_replace_item(build_id, body.category, body.product_id)
    if build is None:
        raise HTTPException(status_code=404, detail="build not found")
    return BuildState(build_id=build_id, items=build)


@router.get("/{build_id}/compatibility", response_model=CompatibilityResponse)
def get_compatibility(build_id: str) -> CompatibilityResponse:
    build = build_service.get_build(build_id)
    if build is None:
        raise HTTPException(status_code=404, detail="build not found")

    issues: list[CompatibilityIssue] = []
    return CompatibilityResponse(
        build_id=build_id,
        ok=True,
        issues=issues,
        estimated_wattage=build_service.estimate_wattage(build_id),
    )


@router.get("/{build_id}/prices", response_model=BuildPricesResponse)
def get_build_prices(build_id: str) -> BuildPricesResponse:
    build = build_service.get_build(build_id)
    if build is None:
        raise HTTPException(status_code=404, detail="build not found")

    return BuildPricesResponse(
        build_id=build_id,
        currency="CNY",
        total=0.0,
        line_items=[
            {
                "category": category,
                "product_id": product_id,
                "merchant": None,
                "price": None,
                "buy_url": None,
            }
            for category, product_id in build.items()
        ],
    )
