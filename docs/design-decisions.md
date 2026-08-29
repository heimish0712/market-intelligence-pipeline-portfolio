# Design decisions

## DD-01 — Resolve company identity once

**Problem:** DART uses `corp_code`, the broker uses `stock_code`, and users search by a human-readable name.

**Decision:** Create a canonical `CompanyRef(company_name, corp_code, stock_code)` before downstream processing.

**Why:** Prevents repeated fuzzy searches and keeps provider-specific identifiers out of analysis logic.

---

## DD-02 — Prefer CFS, record OFS fallback

**Problem:** Some issuers/periods do not return consolidated statements.

**Decision:** Try CFS first, then OFS. Persist the selected source and fallback flag in `DataQuality`.

**Why:** Fallback is a business/data-quality decision, not an implementation detail.

---

## DD-03 — Separate missing from zero

**Problem:** Exploratory code commonly uses `0` for both “not found” and a real zero amount.

**Decision:** Missing values are `None`; actual zero remains numeric zero.

**Why:** Downstream formulas can distinguish “calculated and zero” from “not calculable.”

---

## DD-04 — Make account normalization explainable

**Problem:** DART account names vary and segment rows may collide with consolidated totals.

**Decision:** Match by IFRS account ID first, then exact name, then contains; apply a cleanliness score and retain the selected account name.

**Why:** The chosen value can be inspected and the matching heuristic can be tested independently.

---

## DD-05 — Do not infer cache hits from elapsed time

**Problem:** Execution time is an unreliable proxy for whether a response came from cache.

**Decision:** `CacheStore` returns `{value, hit}` explicitly.

**Why:** Observability should reflect actual state, not timing heuristics.

---

## DD-06 — Fail closed on unavailable valuation inputs

**Problem:** The exploratory code used a default share count and a heuristic forward PBR when inputs were missing.

**Decision:** The portfolio version removes both. Missing denominators make the valuation unavailable.

**Why:** A missing result is preferable to a precise-looking fabricated result.

---

## DD-07 — LLM is presentation, not source of truth

**Problem:** Narrative generation can make an analysis demo look more complete while obscuring which facts are deterministic.

**Decision:** The core pipeline ends at a structured `AnalysisResult`. Any future narrative layer must consume that result and cannot overwrite source facts.

**Why:** Numeric facts remain reproducible and independently verifiable.
