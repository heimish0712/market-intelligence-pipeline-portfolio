import json
from pathlib import Path
import unittest

from src.analysis.fundamental_factors import compute_fundamentals
from src.services.financial_normalizer import FinancialNormalizer


ROOT = Path(__file__).resolve().parents[1]


class FundamentalFactorTests(unittest.TestCase):
    def test_fixture_score_is_traceable(self):
        current = json.loads((ROOT / "sample/financials_current.json").read_text(encoding="utf-8"))
        previous = json.loads((ROOT / "sample/financials_previous.json").read_text(encoding="utf-8"))
        history = FinancialNormalizer().normalize_history(current, previous, source="CFS")
        result = compute_fundamentals(history)
        self.assertEqual(result.available_criteria, 9)
        self.assertEqual(result.score, 8)
        self.assertFalse(result.criteria["current_ratio_improved"])
        self.assertTrue(result.criteria["cash_flow_exceeds_net_income"])


if __name__ == "__main__":
    unittest.main()
