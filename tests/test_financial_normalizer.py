import unittest

from src.services.financial_normalizer import FinancialNormalizer, METRICS


class FinancialNormalizerTests(unittest.TestCase):
    def setUp(self):
        self.normalizer = FinancialNormalizer()

    def test_prefers_clean_total_over_segment_row(self):
        rows = [
            {
                "sj_div": "IS", "account_nm": "매출액", "account_id": "ifrs-full_Revenue",
                "account_detail": "제조부문 segment", "thstrm_amount": "99999", "frmtrm_amount": "88888",
            },
            {
                "sj_div": "IS", "account_nm": "매출액", "account_id": "ifrs-full_Revenue",
                "account_detail": "", "thstrm_amount": "12000", "frmtrm_amount": "10500",
            },
        ]
        match = self.normalizer.extract_metric(rows, METRICS["revenue"])
        self.assertEqual(match.current, 12000)
        self.assertEqual(match.previous, 10500)

    def test_real_zero_is_not_missing(self):
        rows = [{
            "sj_div": "BS", "account_nm": "자본금", "account_id": "ifrs-full_IssuedCapital",
            "account_detail": "", "thstrm_amount": "0", "frmtrm_amount": "0",
        }]
        match = self.normalizer.extract_metric(rows, METRICS["issued_capital"])
        self.assertEqual(match.current, 0)
        self.assertEqual(match.previous, 0)

    def test_missing_metric_returns_none(self):
        match = self.normalizer.extract_metric([], METRICS["revenue"])
        self.assertIsNone(match.current)
        self.assertIsNone(match.previous)


if __name__ == "__main__":
    unittest.main()
