from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    dart_api_key: str = ""
    kiwoom_host: str = "https://api.kiwoom.com"
    kiwoom_app_key: str = ""
    kiwoom_app_secret: str = ""
    cache_dir: Path = Path("cache")

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            dart_api_key=os.getenv("DART_API_KEY", ""),
            kiwoom_host=os.getenv("KIWOOM_HOST", "https://api.kiwoom.com"),
            kiwoom_app_key=os.getenv("KIWOOM_APP_KEY", ""),
            kiwoom_app_secret=os.getenv("KIWOOM_APP_SECRET", ""),
            cache_dir=Path(os.getenv("CACHE_DIR", "cache")),
        )

    def require_dart(self) -> None:
        if not self.dart_api_key:
            raise ValueError("DART_API_KEY is required for live DART requests")

    def require_kiwoom(self) -> None:
        if not self.kiwoom_app_key or not self.kiwoom_app_secret:
            raise ValueError("KIWOOM_APP_KEY and KIWOOM_APP_SECRET are required")
