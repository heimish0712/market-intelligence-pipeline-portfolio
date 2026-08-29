from __future__ import annotations

from typing import Optional

from src.models import FinancialHistory, FundamentalResult


def _safe_div(numerator: Optional[float], denominator: Optional[float]) -> Optional[float]:
    if numerator is None or denominator in (None, 0):
        return None
    return numerator / denominator


def _average(a: Optional[float], b: Optional[float]) -> Optional[float]:
    if a is None or b is None:
        return None
    return (a + b) / 2


def _gt(a: Optional[float], b: Optional[float]) -> Optional[bool]:
    if a is None or b is None:
        return None
    return a > b


def _lt(a: Optional[float], b: Optional[float]) -> Optional[bool]:
    if a is None or b is None:
        return None
    return a < b


def compute_fundamentals(history: FinancialHistory) -> FundamentalResult:
    c = history.current
    p = history.previous
    p2 = history.previous2

    avg_assets_c = _average(c.total_assets, p.total_assets)
    avg_assets_p = _average(p.total_assets, p2.total_assets)

    roa_c = _safe_div(c.net_income, avg_assets_c)
    roa_p = _safe_div(p.net_income, avg_assets_p)
    leverage_c = _safe_div(c.noncurrent_liabilities, c.total_assets)
    leverage_p = _safe_div(p.noncurrent_liabilities, p.total_assets)
    current_ratio_c = _safe_div(c.current_assets, c.current_liabilities)
    current_ratio_p = _safe_div(p.current_assets, p.current_liabilities)
    gross_margin_c = _safe_div(c.gross_profit, c.revenue)
    gross_margin_p = _safe_div(p.gross_profit, p.revenue)
    turnover_c = _safe_div(c.revenue, avg_assets_c)
    turnover_p = _safe_div(p.revenue, avg_assets_p)

    criteria: dict[str, Optional[bool]] = {
        "positive_net_income": None if c.net_income is None else c.net_income > 0,
        "positive_operating_cash_flow": (
            None if c.operating_cash_flow is None else c.operating_cash_flow > 0
        ),
        "roa_improved": _gt(roa_c, roa_p),
        "cash_flow_exceeds_net_income": _gt(c.operating_cash_flow, c.net_income),
        "leverage_improved": _lt(leverage_c, leverage_p),
        "current_ratio_improved": _gt(current_ratio_c, current_ratio_p),
        # Public-data proxy used in the original experiment. See README limitations.
        "no_issued_capital_increase": (
            None
            if c.issued_capital is None or p.issued_capital is None
            else c.issued_capital <= p.issued_capital
        ),
        "gross_margin_improved": _gt(gross_margin_c, gross_margin_p),
        "asset_turnover_improved": _gt(turnover_c, turnover_p),
    }

    available = [value for value in criteria.values() if value is not None]
    score = sum(1 for value in available if value)

    return FundamentalResult(
        score=score,
        available_criteria=len(available),
        criteria=criteria,
        ratios={
            "roa_current": roa_c,
            "roa_previous": roa_p,
            "leverage_current": leverage_c,
            "leverage_previous": leverage_p,
            "current_ratio_current": current_ratio_c,
            "current_ratio_previous": current_ratio_p,
            "gross_margin_current": gross_margin_c,
            "gross_margin_previous": gross_margin_p,
            "asset_turnover_current": turnover_c,
            "asset_turnover_previous": turnover_p,
        },
    )
