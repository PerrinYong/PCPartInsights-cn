from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class BuildItem(BaseModel):
    category: str
    product_id: str


class BuildState(BaseModel):
    build_id: str
    items: Dict[str, str]


class CreateBuildRequest(BaseModel):
    name: Optional[str] = None


class AddBuildItemRequest(BaseModel):
    category: str = Field(min_length=1)
    product_id: str = Field(min_length=1)


class CompatibilityIssue(BaseModel):
    code: str
    message: str


class CompatibilityResponse(BaseModel):
    build_id: str
    ok: bool
    issues: List[CompatibilityIssue]
    estimated_wattage: int


class BuildPricesResponse(BaseModel):
    build_id: str
    currency: str
    total: float
    line_items: List[dict]
