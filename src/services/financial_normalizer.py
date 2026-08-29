from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional

from src.models import DataQuality, FinancialHistory, FinancialPeriod


@dataclass(frozen=True)
class MetricSpec:
    statement_types: tuple[str, ...]
    keywords: tuple[str, ...]
    account_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class MetricMatch:
    current: Optional[float]
    previous: Optional[float]
    account_name: str
    match_score: int


METRICS: dict[str, MetricSpec] = {
    "net_income": MetricSpec(
        ("IS", "CIS"),
        ("지배기업 소유주지분 순이익", "지배기업 소유주지분 당기순이익", "당기순이익"),
        ("ifrs-full_ProfitLossAttributableToOwnersOfParent", "ifrs-full_ProfitLoss"),
    ),
    "operating_cash_flow": MetricSpec(
        ("CF",),
        ("영업활동으로 인한 현금흐름", "영업활동현금흐름"),
        ("ifrs-full_CashFlowsFromUsedInOperatingActivities",),
    ),
    "total_assets": MetricSpec(("BS",), ("자산총계",), ("ifrs-full_Assets",)),
    "noncurrent_liabilities": MetricSpec(
        ("BS",), ("비유동부채", "비유동부채총계"), ("ifrs-full_NoncurrentLiabilities",)
    ),
    "current_assets": MetricSpec(("BS",), ("유동자산",), ("ifrs-full_CurrentAssets",)),
    "current_liabilities": MetricSpec(("BS",), ("유동부채",), ("ifrs-full_CurrentLiabilities",)),
    "issued_capital": MetricSpec(("BS",), ("자본금",), ("ifrs-full_IssuedCapital",)),
    "gross_profit": MetricSpec(("IS", "CIS"), ("매출총이익",), ("ifrs-full_GrossProfit",)),
    "revenue": MetricSpec(("IS", "CIS"), ("매출액", "영업수익"), ("ifrs-full_Revenue",)),
    "total_equity": MetricSpec(
        ("BS",),
        ("지배기업소유주지분", "자본총계", "자본총계(지배기업소유주지분)"),
        ("ifrs-full_EquityAttributableToOwnersOfParent", "ifrs-full_Equity"),
    ),
}


def _compact(value: object) -> str:
    return "".join(str(value or "").split()).lower()


def _parse_amount(value: object) -> Optional[float]:
    if value is None:
        return None
    text = str(value).strip().replace(",", "")
    if text in {"", "-", "None", "nan", "null"}:
        return None
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


class FinancialNormalizer:
    NOISE_TOKENS = ("부문", "금융부문", "제조부문", "기타부문", "별도", "지점", "segment")
    TOTAL_TOKENS = ("연결", "합계", "총계", "total", "consolidated")

    def extract_metric(self, rows: Iterable[dict], spec: MetricSpec) -> MetricMatch:
        candidates: list[tuple[int, float, dict]] = []
        normalized_ids = {_compact(v) for v in spec.account_ids}
        normalized_keywords = [_compact(v) for v in spec.keywords]

        for row in rows:
            if str(row.get("sj_div", "")) not in spec.statement_types:
                continue

            account_id = _compact(row.get("account_id"))
            account_name = _compact(row.get("account_nm"))
            base_score = 0

            if account_id and account_id in normalized_ids:
                base_score = 100
            elif account_name in normalized_keywords:
                base_score = 60
            elif any(keyword and keyword in account_name for keyword in normalized_keywords):
                base_score = 30
            else:
                continue

            detail = _compact(row.get("account_detail"))
            searchable = f"{account_name} {detail}"
            cleanliness = 10
            for token in self.NOISE_TOKENS:
                if _compact(token) in searchable:
                    cleanliness -= 5
            for token in self.TOTAL_TOKENS:
                if _compact(token) in searchable:
                    cleanliness += 5
            if detail in {"", "none", "nan", "-", "null"}:
                cleanliness += 2

            amount = _parse_amount(row.get("thstrm_amount"))
            abs_amount = abs(amount) if amount is not None else 0.0
            candidates.append((base_score + cleanliness, abs_amount, row))

        if not candidates:
            return MetricMatch(None, None, "", 0)

        candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
        score, _, selected = candidates[0]
        return MetricMatch(
            current=_parse_amount(selected.get("thstrm_amount")),
            previous=_parse_amount(selected.get("frmtrm_amount")),
            account_name=str(selected.get("account_nm", "")),
            match_score=score,
        )

    def normalize_history(
        self,
        current_rows: list[dict],
        previous_rows: list[dict],
        *,
        source: str,
        fallback_used: bool = False,
        cache_hit: bool = False,
    ) -> FinancialHistory:
        current_values: dict[str, Optional[float]] = {}
        previous_values: dict[str, Optional[float]] = {}
        previous2_values: dict[str, Optional[float]] = {}
        missing: list[str] = []
        warnings: list[str] = []
        matched: dict[str, str] = {}

        for metric_name, spec in METRICS.items():
            now_match = self.extract_metric(current_rows, spec)
            old_match = self.extract_metric(previous_rows, spec)

            current_values[metric_name] = now_match.current
            previous_values[metric_name] = (
                now_match.previous if now_match.previous is not None else old_match.current
            )
            previous2_values[metric_name] = old_match.previous

            selected_name = now_match.account_name or old_match.account_name
            if selected_name:
                matched[metric_name] = selected_name

            for label, value in (
                ("current", current_values[metric_name]),
                ("previous", previous_values[metric_name]),
                ("previous2", previous2_values[metric_name]),
            ):
                if value is None:
                    missing.append(f"{metric_name}.{label}")

            # DART often repeats the prior-year amount in both adjacent reports.
            # A large mismatch is retained as a warning instead of silently choosing one.
            if now_match.previous is not None and old_match.current is not None:
                denominator = max(abs(now_match.previous), abs(old_match.current), 1.0)
                if abs(now_match.previous - old_match.current) / denominator > 0.01:
                    warnings.append(
                        f"{metric_name}: adjacent reports disagree on prior-year amount"
                    )

        quality = DataQuality(
            financial_source=source,
            fallback_used=fallback_used,
            cache_hit=cache_hit,
            missing_metrics=missing,
            warnings=warnings,
            matched_accounts=matched,
        )
        return FinancialHistory(
            current=FinancialPeriod(**current_values),
            previous=FinancialPeriod(**previous_values),
            previous2=FinancialPeriod(**previous2_values),
            quality=quality,
        )
