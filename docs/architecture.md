# Architecture

## Objective

The public artifact preserves the useful system design from an exploratory personal project while removing credentials, raw company datasets, generated reports, notebooks, and duplicated experiment code.

## End-to-end flow

```text
[Human company name / market candidate]
                 |
                 v
          CorpResolver
     company / corp / stock ID
                 |
        +--------+---------+
        |                  |
        v                  v
   DART Client        Kiwoom Client
 financials             market data
 disclosures                |
        |                    |
        +---------+----------+
                  v
       FinancialNormalizer
      account matching + DQ
                  |
        +---------+----------+
        |                    |
        v                    v
 FundamentalFactors     MarketFactors
        |                    |
        +---------+----------+
                  v
           AnalysisResult
                  |
          ResultExporter
```

## Failure and fallback path

```text
request CFS
   |
   +-- available --> normalize --> analyze
   |
   +-- unavailable
          |
          v
      request OFS
          |
          +-- available --> normalize + fallback_used=True
          |
          +-- unavailable --> explicit error / unavailable result
```

Missing numeric values are represented as `None`; the pipeline does not manufacture a numeric input simply to keep later formulas running.

## Data-quality metadata

Every normalized financial result retains:

- financial statement source (`CFS` or `OFS`)
- whether fallback occurred
- whether both annual statements came from cache
- missing metric/period pairs
- adjacent-report amount mismatches
- selected source account names

This is intentionally part of the result contract rather than debug-only logging.

## Online vs offline execution

The public demo is fixture-driven so a reviewer can execute it without credentials. The live client layer is isolated behind the same downstream pipeline contract. This separation lets deterministic analysis and normalization be tested without network dependence.
