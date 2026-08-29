# Original source → public portfolio mapping

The public repository is a reduced, security-clean adaptation. It does not copy the original project directory wholesale.

| Original personal-project area | Public module | Decision |
|---|---|---|
| `data_fetcher.py / DartCorpCodeManager` preload + search | `services/corp_resolver.py` | Kept and simplified |
| `data_fetcher.py / KiwoomAPIClient` | `clients/kiwoom_client.py` | Kept as API boundary |
| `data_fetcher.py / GoogleNewsRSSFetcher` | `clients/news_client.py` | Optional only |
| `quant_engine._get_dart_with_retry()` | `clients/dart_client.py` | Moved to provider boundary |
| `quant_engine._fetch_fs_cache()` | `dart_client.py` + `cache_store.py` | Split fetch/cache responsibility |
| `quant_engine._extract_metric_clean()` | `financial_normalizer.py` | Core logic retained and made testable |
| `quant_engine` Piotroski calculations | `fundamental_factors.py` | Deterministic calculation only |
| `quant_engine.get_master_data()` | `company_pipeline.py` | Replaced with orchestration only |
| `app_factor_export.get_combined_universe()` | `market_scan_pipeline.py` | Union/dedup logic retained |
| `app_factor_export` technical features | `market_factors.py` | Renamed and de-hyped |
| `app_dart_radar.py` regex classifier | `disclosure_risk.py` | Core idea retained; labels standardized |
| `dart_summarizer.py` / Gemini prompts | not in core pipeline | Excluded from source-of-truth path |
| `market_screener.py`, `smart_pipeline.py`, old entrypoints | excluded | Legacy/contract drift removed |
| notebooks, caches, PDFs, raw CSV/XLSX, fonts, backups | excluded | Not needed for review; may contain real data |

## Deliberate corrections from the exploratory version

- missing financial metric: `0` → `None`
- missing share count: fabricated fallback removed
- forward PBR heuristic removed
- cache source inferred from latency → explicit cache-hit metadata
- weekend-only market-date rule → bounded backward lookup
- broad `except: pass` in core logic → explicit boundary exceptions or unavailable states
- marketing-style signal labels → neutral feature names
