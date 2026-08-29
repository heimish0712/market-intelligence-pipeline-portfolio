from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import tempfile
from typing import Any, Callable


@dataclass(frozen=True)
class CacheRead:
    value: Any
    hit: bool


class CacheStore:
    """Small JSON cache with explicit hit metadata and atomic writes."""

    _SAFE_KEY = re.compile(r"^[A-Za-z0-9_.-]+$")

    def __init__(self, root: str | Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        if not self._SAFE_KEY.fullmatch(key):
            raise ValueError(f"Unsafe cache key: {key!r}")
        return self.root / f"{key}.json"

    def read_json(self, key: str) -> CacheRead:
        path = self._path(key)
        if not path.exists():
            return CacheRead(None, False)
        with path.open("r", encoding="utf-8") as f:
            return CacheRead(json.load(f), True)

    def write_json(self, key: str, value: Any) -> None:
        path = self._path(key)
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=self.root, delete=False, suffix=".tmp"
        ) as tmp:
            json.dump(value, tmp, ensure_ascii=False, indent=2)
            temp_name = tmp.name
        os.replace(temp_name, path)

    def get_or_load(self, key: str, loader: Callable[[], Any]) -> CacheRead:
        cached = self.read_json(key)
        if cached.hit:
            return cached
        value = loader()
        self.write_json(key, value)
        return CacheRead(value, False)
