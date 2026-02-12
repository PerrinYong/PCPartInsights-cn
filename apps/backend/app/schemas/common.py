from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    env: str


class PageMeta(BaseModel):
    page: int
    page_size: int
    total: int
