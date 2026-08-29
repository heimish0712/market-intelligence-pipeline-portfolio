from __future__ import annotations

from typing import Iterable


ETF_ETN_KEYWORDS = (
    "KODEX", "TIGER", "ACE", "SOL", "RISE", "HANARO", "ARIRANG", "KOSEF", "KBSTAR",
    "레버리지", "인버스", "선물", "ETN", "코스닥150", "HEDGED", "액티브", "단기채", "채권",
    "MSCI", "골드", "미국나스닥", "S&P500", "국채",
)


def _num(value: object) -> float:
    try:
        return float(str(value or 0).replace(",", ""))
    except ValueError:
        return 0.0


def _stock_code(row: dict) -> str:
    return str(row.get("stk_cd") or row.get("stock_code") or "").replace("A", "").split("_")[0]


def merge_rankings(value_rows: Iterable[dict], volume_rows: Iterable[dict]) -> list[dict]:
    """Union two broker rankings by stock code; preserves both liquidity vectors."""
    merged: dict[str, dict] = {}
    for source, rows in (("value", value_rows), ("volume", volume_rows)):
        for row in rows:
            code = _stock_code(row)
            if not code:
                continue
            item = merged.setdefault(
                code,
                {
                    "stock_code": code,
                    "company_name": str(row.get("stk_nm") or row.get("company_name") or ""),
                    "raw_value": 0.0,
                    "raw_volume": 0.0,
                },
            )
            if source == "value":
                item["raw_value"] = max(item["raw_value"], _num(row.get("trde_prica") or row.get("raw_value")))
            else:
                item["raw_volume"] = max(item["raw_volume"], _num(row.get("now_trde_qty") or row.get("raw_volume")))
    return list(merged.values())


def filter_common_equity(rows: Iterable[dict]) -> list[dict]:
    result = []
    for row in rows:
        upper_name = str(row.get("company_name", "")).upper()
        if any(keyword.upper() in upper_name for keyword in ETF_ETN_KEYWORDS):
            continue
        result.append(dict(row))
    return result


def _minmax(values: list[float]) -> list[float]:
    if not values:
        return []
    low, high = min(values), max(values)
    if high == low:
        return [25.0 for _ in values]
    return [(value - low) / (high - low) * 50 for value in values]


def rank_candidates(rows: Iterable[dict]) -> list[dict]:
    """Rank only rows with sufficient market-cap and price inputs; never invent denominators."""
    valid: list[dict] = []
    for row in rows:
        market_cap = _num(row.get("market_cap"))
        price = _num(row.get("price"))
        raw_value = _num(row.get("raw_value"))
        raw_volume = _num(row.get("raw_volume"))
        if market_cap <= 0 or price <= 0:
            continue
        shares = market_cap / price
        if shares <= 0:
            continue
        item = dict(row)
        item["value_turnover"] = raw_value / market_cap
        item["volume_turnover"] = raw_volume / shares
        valid.append(item)

    value_scores = _minmax([row["value_turnover"] for row in valid])
    volume_scores = _minmax([row["volume_turnover"] for row in valid])
    for row, value_score, volume_score in zip(valid, value_scores, volume_scores):
        row["liquidity_score"] = round(value_score + volume_score, 2)

    return sorted(valid, key=lambda row: row["liquidity_score"], reverse=True)
