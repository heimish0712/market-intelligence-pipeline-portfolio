from __future__ import annotations

from dataclasses import asdict
import csv
import json
from pathlib import Path

from src.models import AnalysisResult


class ResultExporter:
    @staticmethod
    def to_dict(result: AnalysisResult) -> dict:
        return asdict(result)

    @classmethod
    def write_json(cls, result: AnalysisResult, path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(cls.to_dict(result), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return target

    @classmethod
    def write_summary_csv(cls, results: list[AnalysisResult], path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=[
                    "company_name", "stock_code", "f_score", "available_criteria",
                    "close", "mfi14", "risk_count", "financial_source", "fallback_used",
                ],
            )
            writer.writeheader()
            for result in results:
                writer.writerow(
                    {
                        "company_name": result.company.company_name,
                        "stock_code": result.company.stock_code,
                        "f_score": result.fundamentals.score,
                        "available_criteria": result.fundamentals.available_criteria,
                        "close": result.market.close,
                        "mfi14": result.market.mfi14,
                        "risk_count": len(result.disclosure_risks),
                        "financial_source": result.data_quality.financial_source,
                        "fallback_used": result.data_quality.fallback_used,
                    }
                )
        return target
