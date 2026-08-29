from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
import io
import time
import zipfile
from typing import Any

from src.config import Settings
from src.services.cache_store import CacheStore


class ExternalAPIError(RuntimeError):
    pass


@dataclass(frozen=True)
class StatementFetch:
    rows: list[dict]
    fs_div: str
    fallback_used: bool
    cache_hit: bool


class DartClient:
    BASE_URL = "https://opendart.fss.or.kr/api"

    def __init__(self, settings: Settings, cache: CacheStore | None = None):
        self.settings = settings
        self.settings.require_dart()
        self.cache = cache

    @staticmethod
    def _requests():
        try:
            import requests
        except ImportError as exc:
            raise RuntimeError("Install requests for live API integrations") from exc
        return requests

    def _get_json(self, endpoint: str, params: dict[str, Any], max_retries: int = 3) -> dict:
        requests = self._requests()
        payload = dict(params)
        payload["crtfc_key"] = self.settings.dart_api_key
        last_error: Exception | None = None
        for attempt in range(max_retries):
            try:
                response = requests.get(f"{self.BASE_URL}/{endpoint}", params=payload, timeout=10)
                response.raise_for_status()
                data = response.json()
                if data.get("status") == "020":  # request limit / temporary DART throttle
                    time.sleep(1.5 * (attempt + 1))
                    continue
                return data
            except Exception as exc:  # boundary converts transport failures to one domain error
                last_error = exc
                time.sleep(0.5 * (attempt + 1))
        raise ExternalAPIError(f"DART request failed: {endpoint}") from last_error

    def download_corp_code_xml(self) -> str:
        requests = self._requests()
        response = requests.get(
            f"{self.BASE_URL}/corpCode.xml",
            params={"crtfc_key": self.settings.dart_api_key},
            timeout=20,
        )
        response.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
            names = archive.namelist()
            if not names:
                raise ExternalAPIError("DART corpCode archive was empty")
            return archive.read(names[0]).decode("utf-8")

    def _load_statement(self, corp_code: str, year: int, report_code: str, fs_div: str) -> tuple[list[dict], bool]:
        key = f"dart_{corp_code}_{year}_{report_code}_{fs_div.lower()}"
        if self.cache:
            cached = self.cache.read_json(key)
            if cached.hit:
                return list(cached.value), True

        data = self._get_json(
            "fnlttSinglAcntAll.json",
            {
                "corp_code": corp_code,
                "bsns_year": str(year),
                "reprt_code": report_code,
                "fs_div": fs_div,
            },
        )
        rows = data.get("list", []) if data.get("status") == "000" else []
        if rows and self.cache:
            self.cache.write_json(key, rows)
        return list(rows), False

    def fetch_financial_statement(self, corp_code: str, year: int, report_code: str = "11011") -> StatementFetch:
        cfs_rows, cfs_cache = self._load_statement(corp_code, year, report_code, "CFS")
        if cfs_rows:
            return StatementFetch(cfs_rows, "CFS", False, cfs_cache)

        ofs_rows, ofs_cache = self._load_statement(corp_code, year, report_code, "OFS")
        if ofs_rows:
            return StatementFetch(ofs_rows, "OFS", True, ofs_cache)
        raise ExternalAPIError(f"No financial statement available for {corp_code}/{year}/{report_code}")

    def fetch_company_info(self, corp_code: str) -> dict:
        return self._get_json("company.json", {"corp_code": corp_code})

    def list_disclosures(self, corp_code: str, months: int = 36) -> list[dict]:
        end = date.today()
        start = end - timedelta(days=30 * months)
        page_no = 1
        results: list[dict] = []
        while True:
            data = self._get_json(
                "list.json",
                {
                    "corp_code": corp_code,
                    "bgn_de": start.strftime("%Y%m%d"),
                    "end_de": end.strftime("%Y%m%d"),
                    "page_no": page_no,
                    "page_count": 100,
                },
            )
            if data.get("status") != "000":
                break
            results.extend(data.get("list", []))
            total_page = int(data.get("total_page") or 1)
            if page_no >= total_page:
                break
            page_no += 1
        return results
