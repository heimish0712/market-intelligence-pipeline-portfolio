from __future__ import annotations

import re
from typing import Iterable

from src.models import DisclosureRisk


_RULES = [
    (
        "EQUITY_ISSUANCE",
        "HIGH",
        re.compile(r"(전환사채|신주인수권|교환사채|유상증자).*결정"),
    ),
    (
        "CONVERSION_PRICE_ADJUSTMENT",
        "HIGH",
        re.compile(r"(전환가|행사가).*조정"),
    ),
    ("BOND_REPURCHASE", "MEDIUM", re.compile(r"사채.*취득")),
    (
        "CONVERSION_EXERCISE",
        "HIGH",
        re.compile(r"(전환청구|신주인수|교환청구).*행사"),
    ),
    ("SHARE_PLEDGE", "MEDIUM", re.compile(r"담보제공|주식담보")),
    (
        "LOCKUP_OR_BLOCK_TRADE",
        "MEDIUM",
        re.compile(r"보호예수|의무보유|시간외대량매매|블록딜"),
    ),
]


def classify_disclosure(item: dict) -> DisclosureRisk | None:
    report_name = str(item.get("report_nm", "")).replace("\r", " ").replace("\n", " ").strip()
    normalized = report_name.replace(" ", "")
    for event_type, risk_level, pattern in _RULES:
        if pattern.search(normalized):
            return DisclosureRisk(
                event_type=event_type,
                risk_level=risk_level,
                report_name=report_name,
                receipt_date=str(item.get("rcept_dt", "")),
                receipt_no=str(item.get("rcept_no", "")),
            )
    return None


def classify_disclosures(items: Iterable[dict]) -> list[DisclosureRisk]:
    risks: list[DisclosureRisk] = []
    for item in items:
        risk = classify_disclosure(item)
        if risk is not None:
            risks.append(risk)
    return risks
