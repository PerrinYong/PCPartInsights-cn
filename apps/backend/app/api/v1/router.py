from fastapi import APIRouter

from app.api.v1.parts import router as parts_router
from app.api.v1.builds import router as builds_router


router = APIRouter(prefix="/api/v1")
router.include_router(parts_router)
router.include_router(builds_router)
