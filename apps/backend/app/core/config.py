from pathlib import Path
import os
from typing import Optional


class Settings:
    def __init__(self) -> None:
        self.env = os.getenv("PCFACTS_ENV", "dev")
        self.repo_root = Path(__file__).resolve().parents[4]
        self.data_root = Path(os.getenv("PCFACTS_DATA_ROOT", str(self.repo_root / "var" / "pcfacts")))
        self.current_file = self.data_root / "CURRENT"
        self.sqlite_filename = os.getenv("PCFACTS_PRODUCT_SQLITE_FILENAME", "product_facts.sqlite")

    def resolve_product_sqlite(self) -> Optional[Path]:
        if self.current_file.exists():
            release_id = self.current_file.read_text(encoding="utf-8").strip()
            if release_id:
                candidate = self.data_root / "releases" / release_id / self.sqlite_filename
                if candidate.exists():
                    return candidate

        fallback = self.repo_root / "var" / "pcfacts" / "releases"
        if fallback.exists():
            entries = sorted([p for p in fallback.iterdir() if p.is_dir()], reverse=True)
            for entry in entries:
                candidate = entry / self.sqlite_filename
                if candidate.exists():
                    return candidate
        return None


settings = Settings()
