import json
import re
from pathlib import Path
from typing import Any, Dict, Optional

from app.core.config import settings


class MarketLoopService:
    def __init__(self) -> None:
        self.repo_root = Path(__file__).resolve().parents[4]
        self.market_facts_root = self.repo_root / "market_facts"
        self.data_root = settings.data_root

    def get_daily_report(self, day: Optional[str]) -> Optional[Dict[str, Any]]:
        if not _valid_day(day):
            return None
        target = self._resolve_day_dir(self._market_reports_root(), day)
        if target is None:
            target = self._resolve_day_dir(self.market_facts_root / "reports", day)
        if target is None:
            return None
        path = target / "daily_report.json"
        return self._read_json(path)

    def get_review_queue(self, day: Optional[str]) -> Optional[Dict[str, Any]]:
        if not _valid_day(day):
            return None
        target = self._resolve_day_dir(self._market_review_root(), day)
        if target is None:
            target = self._resolve_day_dir(
                self.market_facts_root / "review_queue" / "jd_union", day
            )
        if target is None:
            return None
        path = target / "review_queue.json"
        return self._read_json(path)

    def get_mapping(self, day: Optional[str]) -> Optional[Dict[str, Any]]:
        if not _valid_day(day):
            return None
        target = self._resolve_day_dir(self._market_mapping_root(), day)
        if target is None:
            target = self._resolve_day_dir(
                self.market_facts_root / "mapping" / "jd_union", day
            )
        if target is None:
            return None
        path = target / "mapping.json"
        return self._read_json(path)

    def _resolve_day_dir(self, base_dir: Path, day: Optional[str]) -> Optional[Path]:
        if day:
            candidate = base_dir / day
            if (
                _is_within(base_dir, candidate)
                and candidate.exists()
                and candidate.is_dir()
            ):
                return candidate
            return None

        if not base_dir.exists() or not base_dir.is_dir():
            return None
        entries = sorted([p for p in base_dir.iterdir() if p.is_dir()], reverse=True)
        return entries[0] if entries else None

    def _current_release_dir(self) -> Optional[Path]:
        current = self.data_root / "CURRENT"
        if not current.exists():
            return None
        release_id = current.read_text(encoding="utf-8").strip()
        if not release_id:
            return None
        release_dir = self.data_root / "releases" / release_id
        if release_dir.exists() and release_dir.is_dir():
            return release_dir
        return None

    def _market_reports_root(self) -> Path:
        release_dir = self._current_release_dir()
        if release_dir is None:
            return self.market_facts_root / "reports"
        return release_dir / "market_facts" / "reports"

    def _market_mapping_root(self) -> Path:
        release_dir = self._current_release_dir()
        if release_dir is None:
            return self.market_facts_root / "mapping" / "jd_union"
        return release_dir / "market_facts" / "mapping" / "jd_union"

    def _market_review_root(self) -> Path:
        release_dir = self._current_release_dir()
        if release_dir is None:
            return self.market_facts_root / "review_queue" / "jd_union"
        return release_dir / "market_facts" / "review_queue" / "jd_union"

    @staticmethod
    def _read_json(path: Path) -> Optional[Dict[str, Any]]:
        if not path.exists():
            return None
        with path.open("r", encoding="utf-8") as f:
            payload = json.load(f)
        if isinstance(payload, dict):
            return payload
        return None


market_loop_service = MarketLoopService()


def _valid_day(day: Optional[str]) -> bool:
    if day is None:
        return True
    return bool(re.fullmatch(r"\d{8}", day))


def _is_within(base_dir: Path, candidate: Path) -> bool:
    try:
        candidate.resolve().relative_to(base_dir.resolve())
        return True
    except ValueError:
        return False
