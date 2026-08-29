from __future__ import annotations

import csv
import json
from pathlib import Path

from src.models import CompanyRef
from src.pipeline.company_pipeline import CompanyPipeline
from src.reporting.result_exporter import ResultExporter


ROOT = Path(__file__).resolve().parent
SAMPLE = ROOT / "sample"


def load_json(name: str):
    return json.loads((SAMPLE / name).read_text(encoding="utf-8"))


def load_market_csv() -> list[dict]:
    with (SAMPLE / "market_data.csv").open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def main() -> None:
    company = CompanyRef("SAMPLE TECH", "00000000", "000000")
    result = CompanyPipeline().analyze_from_rows(
        company=company,
        current_financial_rows=load_json("financials_current.json"),
        previous_financial_rows=load_json("financials_previous.json"),
        market_rows=load_market_csv(),
        disclosures=load_json("disclosures.json"),
        financial_source="CFS",
        metadata={"mode": "offline-demo", "fixture": "synthetic"},
    )

    output = ResultExporter.write_json(result, SAMPLE / "demo_result.json")
    print(f"Company                 {result.company.company_name}")
    print(
        f"Piotroski-style score   {result.fundamentals.score} / "
        f"{result.fundamentals.available_criteria} available criteria"
    )
    print(f"Financial source        {result.data_quality.financial_source}")
    print(f"Fallback used           {result.data_quality.fallback_used}")
    print(f"Disclosure risks        {len(result.disclosure_risks)}")
    print(f"Result JSON             {output.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
