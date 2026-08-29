import csv
import json
from pathlib import Path
import unittest

from src.models import CompanyRef
from src.pipeline.company_pipeline import CompanyPipeline


ROOT = Path(__file__).resolve().parents[1]


class PipelineTests(unittest.TestCase):
    def test_end_to_end_offline_fixture(self):
        current = json.loads((ROOT / "sample/financials_current.json").read_text(encoding="utf-8"))
        previous = json.loads((ROOT / "sample/financials_previous.json").read_text(encoding="utf-8"))
        disclosures = json.loads((ROOT / "sample/disclosures.json").read_text(encoding="utf-8"))
        with (ROOT / "sample/market_data.csv").open("r", encoding="utf-8") as f:
            market = list(csv.DictReader(f))

        result = CompanyPipeline().analyze_from_rows(
            company=CompanyRef("SAMPLE TECH", "00000000", "000000"),
            current_financial_rows=current,
            previous_financial_rows=previous,
            market_rows=market,
            disclosures=disclosures,
            financial_source="CFS",
        )
        self.assertEqual(result.fundamentals.score, 8)
        self.assertEqual(result.fundamentals.available_criteria, 9)
        self.assertEqual(len(result.disclosure_risks), 2)
        self.assertEqual(result.data_quality.financial_source, "CFS")
        self.assertEqual(result.data_quality.missing_metrics, [])
        self.assertIsNotNone(result.market.sma20)


if __name__ == "__main__":
    unittest.main()
