from __future__ import annotations

from urllib.parse import quote
import xml.etree.ElementTree as ET


class NewsClient:
    """Optional headline source. It is not used as a numeric source of truth."""

    BASE_URL = "https://news.google.com/rss/search"

    @staticmethod
    def _requests():
        try:
            import requests
        except ImportError as exc:
            raise RuntimeError("Install requests for live news integration") from exc
        return requests

    def fetch_headlines(self, company_name: str, limit: int = 10) -> list[str]:
        query = quote(f'"{company_name}" AND (주가 OR 공시 OR 실적 OR 주식)')
        url = f"{self.BASE_URL}?q={query}&hl=ko&gl=KR&ceid=KR:ko"
        response = self._requests().get(url, timeout=10)
        response.raise_for_status()
        root = ET.fromstring(response.text)
        headlines: list[str] = []
        for item in root.findall(".//item")[:limit]:
            title = (item.findtext("title") or "").strip()
            if " - " in title:
                title = title.rsplit(" - ", 1)[0]
            if title:
                headlines.append(title)
        return headlines
