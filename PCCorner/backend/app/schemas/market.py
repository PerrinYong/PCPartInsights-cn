from typing import Any, Dict, Optional

from pydantic import BaseModel


class MarketArtifactResponse(BaseModel):
    day: Optional[str]
    artifact: Dict[str, Any]
