# Multi-source Market Intelligence Pipeline

A portfolio adaptation of a personal stock-analysis project that combined **Open DART filings, Kiwoom market data, disclosure events, and optional news** into a repeatable analysis pipeline.

The portfolio version intentionally focuses on the engineering and product decisions behind the workflow rather than investment claims. Real credentials, raw company data, generated PDFs, caches, notebooks, and experimental legacy code are excluded.

## 1. Problem

The original project started as a practical question: how can repeated company analysis be turned into a system instead of a sequence of manual lookups?

The main implementation problems were not the formulas themselves:

- DART and broker APIs identify the same company with different IDs.
- DART financial rows vary by account ID, Korean account name, consolidated/separate statement, and segment detail.
- Missing data and a real numeric zero must not be treated as the same state.
- External APIs can rate-limit, fail, paginate, or return no data for a requested statement type.
- A score is only useful if the reason behind the score can be inspected later.
- LLM output should not become the source of truth for numeric facts.

## 2. Architecture

```text
DART corp / financial / disclosure data ----+
                                             |
Kiwoom ranking / chart / flow data ----------+--> canonical company identity
                                             |             |
Optional news RSS ---------------------------+             v
                                                    normalization
                                                         |
                                   +---------------------+--------------------+
                                   |                                          |
                           fundamental factors                         market factors
                                   |                                          |
                                   +---------------------+--------------------+
                                                         |
                                                 analysis result
                                                         |
                                           JSON / CSV / optional narrative
```

The important boundary is between **data acquisition**, **normalization**, **deterministic analysis**, and **presentation**. An LLM is not required for the pipeline to produce a result.

## 3. Key design decisions

### Canonical company identity

A company is represented as `(company_name, corp_code, stock_code)` before downstream processing. This isolates DART and broker-specific identifiers from the rest of the pipeline.

### CFS first, OFS fallback

Financial statements are requested as consolidated statements first. If unavailable, the DART client explicitly falls back to separate statements and records that fallback in data-quality metadata.

### Confidence-based financial normalization

Financial rows are matched in this order:

1. IFRS `account_id`
2. exact normalized account name
3. keyword containment
4. cleanliness scoring to penalize segment/separate/noisy rows and prefer consolidated/total rows

The selected account name is retained for traceability.

### Missing is not zero

If a value cannot be found, the normalizer returns `None`. A real numeric `0` remains `0`. Factors depending on unavailable data are reported as unavailable instead of silently receiving a zero score.

### Explainable factor output

The Piotroski-style score is returned with each individual criterion, the number of available criteria, and the underlying ratios. This makes the result re-checkable.

### Explicit cache state

Cache hits are returned as metadata by `CacheStore`; cache state is never inferred from execution time.

### No invented valuation inputs

The original experimental code had fallback assumptions for missing share counts and a heuristic forward PBR. Those are intentionally removed. If an input is unavailable, valuation is unavailable.

## 4. Repository structure

```text
src/clients/      external API boundaries
src/services/     company resolution, normalization, cache
src/analysis/     deterministic factor calculations
src/pipeline/     end-to-end orchestration
src/reporting/    serialization/export
sample/           synthetic, non-production fixtures
tests/            unit and end-to-end tests
docs/             architecture and design rationale
```

See [`docs/source-mapping.md`](docs/source-mapping.md) for how the original personal-project modules were reduced into this public portfolio version.

## 5. Offline demo

The demo uses synthetic fixtures and does **not** require API keys.

```bash
python demo.py
```

It loads DART-shaped financial rows, market history, and disclosure titles, then runs the same normalization and analysis code used by the pipeline.

Expected output includes:

```text
Company                 SAMPLE TECH
Piotroski-style score   8 / 9 available criteria
Financial source        CFS
Fallback used           False
Disclosure risks        2
```

The full structured result is written to `sample/demo_result.json`.

## 6. Tests

The tests use Python's standard-library `unittest` runner:

```bash
python -m unittest discover -s tests -v
```

Coverage is intentionally focused on the failure-prone parts of the system:

- account matching and segment-noise rejection
- `None` vs real zero handling
- factor-level score traceability
- disclosure classification
- end-to-end fixture execution

## 7. Optional live integrations

The live clients require environment variables. Copy `.env.example` values into your own environment; do not commit real credentials.

```text
DART_API_KEY
KIWOOM_HOST
KIWOOM_APP_KEY
KIWOOM_APP_SECRET
```

`requests` is only needed for live external-API clients. The offline demo and tests use the standard library.

## 8. What this project demonstrates

This repository is not presented as a trading strategy or investment-performance claim. It demonstrates a broader product/technical workflow:

- decomposing an ambiguous analysis task into data domains and processing stages
- integrating providers with incompatible schemas and identifiers
- defining fallback rules and data-quality states
- making calculated outputs explainable and reproducible
- isolating experimental/AI presentation layers from source-of-truth calculations
- reducing a large exploratory codebase into a small, reviewable public artifact

## 9. Limitations

- DART account structures still vary by issuer; the matcher is defensive, not universally complete.
- `issued_capital` is used as a public-data proxy for the no-new-equity Piotroski criterion; it is not equivalent to a full corporate-action share reconciliation.
- Technical indicators are descriptive features, not claims of predictive validity.
- Live Kiwoom request/response contracts can change and require valid user credentials.
- This public version deliberately omits personal raw datasets and generated investment reports.
