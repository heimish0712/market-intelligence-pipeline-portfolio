import unittest

from src.analysis.disclosure_risk import classify_disclosure, classify_disclosures


class DisclosureRiskTests(unittest.TestCase):
    def test_equity_issuance(self):
        risk = classify_disclosure({"report_nm": "전환사채권 발행 결정"})
        self.assertIsNotNone(risk)
        self.assertEqual(risk.event_type, "EQUITY_ISSUANCE")
        self.assertEqual(risk.risk_level, "HIGH")

    def test_ir_notice_is_not_a_risk(self):
        self.assertIsNone(classify_disclosure({"report_nm": "기업설명회(IR)개최"}))

    def test_multiple_categories(self):
        risks = classify_disclosures([
            {"report_nm": "전환가액의조정"},
            {"report_nm": "최대주주 주식담보제공"},
        ])
        self.assertEqual([risk.event_type for risk in risks], [
            "CONVERSION_PRICE_ADJUSTMENT", "SHARE_PLEDGE"
        ])


if __name__ == "__main__":
    unittest.main()
