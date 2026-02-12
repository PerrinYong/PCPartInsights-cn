from typing import List, Optional
from pydantic import BaseModel


class PartSummary(BaseModel):
    opendb_id: str
    source_layer: str
    category: str
    name: str
    manufacturer: Optional[str] = None
    series: Optional[str] = None
    variant: Optional[str] = None


class PartListResponse(BaseModel):
    items: List[PartSummary]
    page: int
    page_size: int
    total: int


class PartDetailResponse(BaseModel):
    part: PartSummary
    part_numbers: List[str]
    path: str
