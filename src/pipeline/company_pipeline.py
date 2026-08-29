from __future__ import annotations

from datetime import date, timedelta

from src.analysis.disclosure_risk import classify_disclosures
from src.analysis.fundamental_factors import compute_fundamentals
from src.analysis.market_factors import analyze_market
from src.models import AnalysisResult, CompanyRef
from src.services.financial_normalizer import FinancialNormalizer


class CompanyPipeline:
    def __init__(self, normalizer: FinancialNormalizer | None = None):
        self.normalizer = normalizer or FinancialNormalizer()

    def analyze_from_rows(
        self,
        *,
        company: CompanyRef,
        current_financial_rows: list[dict],
        previous_financial_rows: list[dict],
        market_rows: list[dict],
        disclosures: list[dict],
        financial_source: str = "CFS",
        fallback_used: bool = False,
        cache_hit: bool = False,
        metadata: dict | None = None,
    ) -> AnalysisResult:
        history = self.normalizer.normalize_history(
            current_financial_rows,
            previous_financial_rows,
            source=financial_source,
            fallback_used=fallback_used,
            cache_hit=cache_hit,
        )
        return AnalysisResult(
            company=company,
            fundamentals=compute_fundamentals(history),
            market=analyze_market(market_rows),
            disclosure_risks=classify_disclosures(disclosures),
            data_quality=history.quality,
            metadata=metadata or {},
        )

    def analyze_live(self, *, company: CompanyRef, base_year: int, dart_client, kiwoom_client) -> AnalysisResult:
        current = dart_client.fetch_financial_statement(company.corp_code, base_year)
        previous = dart_client.fetch_financial_statement(company.corp_code, base_year - 1)

        # Search backwards rather than assuming weekends are the only non-trading days.
        market_rows: list[dict] = []
        market_date = date.today()
        for _ in range(10):
            market_rows = kiwoom_client.fetch_daily_chart(company.stock_code, market_date.strftime("%Y%m%d"))
            if market_rows:
                break
            market_date -= timedelta(days=1)

        disclosures = dart_client.list_disclosures(company.corp_code, months=36)
        source = current.fs_div
        fallback = current.fallback_used or previous.fallback_used
        cache_hit = current.cache_hit and previous.cache_hit

        return self.analyze_from_rows(
            company=company,
            current_financial_rows=current.rows,
            previous_financial_rows=previous.rows,
            market_rows=market_rows,
            disclosures=disclosures,
            financial_source=source,
            fallback_used=fallback,
            cache_hit=cache_hit,
            metadata={"market_date": market_date.isoformat(), "mode": "live"},
        )
