from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass(frozen=True)
class CompanyRef:
    company_name: str
    corp_code: str
    stock_code: str


@dataclass
class DataQuality:
    financial_source: str
    fallback_used: bool = False
    cache_hit: bool = False
    missing_metrics: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    matched_accounts: dict[str, str] = field(default_factory=dict)


@dataclass
class FinancialPeriod:
    net_income: Optional[float] = None
    operating_cash_flow: Optional[float] = None
    total_assets: Optional[float] = None
    noncurrent_liabilities: Optional[float] = None
    current_assets: Optional[float] = None
    current_liabilities: Optional[float] = None
    issued_capital: Optional[float] = None
    gross_profit: Optional[float] = None
    revenue: Optional[float] = None
    total_equity: Optional[float] = None


@dataclass
class FinancialHistory:
    current: FinancialPeriod
    previous: FinancialPeriod
    previous2: FinancialPeriod
    quality: DataQuality


@dataclass
class FundamentalResult:
    score: int
    available_criteria: int
    criteria: dict[str, Optional[bool]]
    ratios: dict[str, Optional[float]]


@dataclass
class MarketSignals:
    close: Optional[float]
    sma20: Optional[float]
    price_gap_to_sma20_pct: Optional[float]
    obv: Optional[float]
    obv_rising: Optional[bool]
    mfi14: Optional[float]
    rsi14: Optional[float]
    volume_oscillator_pct: Optional[float]


@dataclass
class DisclosureRisk:
    event_type: str
    risk_level: str
    report_name: str
    receipt_date: str = ""
    receipt_no: str = ""


@dataclass
class AnalysisResult:
    company: CompanyRef
    fundamentals: FundamentalResult
    market: MarketSignals
    disclosure_risks: list[DisclosureRisk]
    data_quality: DataQuality
    metadata: dict[str, Any] = field(default_factory=dict)
