import uuid
from typing import Dict, Optional


class BuildService:
    def __init__(self) -> None:
        self._builds: Dict[str, Dict[str, str]] = {}

    def create_build(self) -> str:
        build_id = str(uuid.uuid4())
        self._builds[build_id] = {}
        return build_id

    def get_build(self, build_id: str) -> Optional[Dict[str, str]]:
        return self._builds.get(build_id)

    def add_or_replace_item(self, build_id: str, category: str, product_id: str) -> Optional[Dict[str, str]]:
        build = self._builds.get(build_id)
        if build is None:
            return None
        build[category] = product_id
        return build

    def estimate_wattage(self, build_id: str) -> int:
        build = self._builds.get(build_id)
        if build is None:
            return 0
        return 120 if build else 0


build_service = BuildService()
