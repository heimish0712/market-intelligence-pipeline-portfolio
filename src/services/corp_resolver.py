from __future__ import annotations

from pathlib import Path
import xml.etree.ElementTree as ET

from src.models import CompanyRef


def _compact(value: str) -> str:
    return "".join(str(value or "").split()).upper()


def _is_subsequence(needle: str, haystack: str) -> bool:
    if not needle:
        return False
    i = 0
    for char in haystack:
        if char == needle[i]:
            i += 1
            if i == len(needle):
                return True
    return False


class CorpResolver:
    """Resolves human company names into DART + broker identifiers once."""

    def __init__(self, companies: list[CompanyRef]):
        self._companies = companies

    @classmethod
    def from_xml_text(cls, xml_text: str) -> "CorpResolver":
        root = ET.fromstring(xml_text)
        companies: list[CompanyRef] = []
        for node in root.findall("list"):
            stock_code = (node.findtext("stock_code") or "").strip()
            if not stock_code:
                continue
            companies.append(
                CompanyRef(
                    company_name=(node.findtext("corp_name") or "").strip(),
                    corp_code=(node.findtext("corp_code") or "").strip(),
                    stock_code=stock_code,
                )
            )
        return cls(companies)

    @classmethod
    def from_xml_file(cls, path: str | Path) -> "CorpResolver":
        return cls.from_xml_text(Path(path).read_text(encoding="utf-8"))

    def search(self, keyword: str, limit: int = 10) -> list[CompanyRef]:
        target = _compact(keyword)
        ranked: list[tuple[int, int, CompanyRef]] = []
        for company in self._companies:
            name = _compact(company.company_name)
            if not _is_subsequence(target, name):
                continue
            if target == name:
                score = 1
            elif target in name:
                score = 2
            else:
                score = 3
            ranked.append((score, len(name), company))
        ranked.sort(key=lambda item: (item[0], item[1], item[2].company_name))
        return [item[2] for item in ranked[:limit]]

    def resolve_one(self, keyword: str) -> CompanyRef:
        matches = self.search(keyword, limit=1)
        if not matches:
            raise LookupError(f"No listed company matched {keyword!r}")
        return matches[0]
