from __future__ import annotations

from datetime import date
from typing import Any

from src.config import Settings


class KiwoomAPIError(RuntimeError):
    pass


class KiwoomClient:
    """Thin boundary around the broker HTTP API used by the original project."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.settings.require_kiwoom()
        self.token = self._issue_token()

    @staticmethod
    def _requests():
        try:
            import requests
        except ImportError as exc:
            raise RuntimeError("Install requests for live API integrations") from exc
        return requests

    def _issue_token(self) -> str:
        requests = self._requests()
        response = requests.post(
            f"{self.settings.kiwoom_host}/oauth2/token",
            headers={"Content-Type": "application/json;charset=UTF-8"},
            json={
                "grant_type": "client_credentials",
                "appkey": self.settings.kiwoom_app_key,
                "secretkey": self.settings.kiwoom_app_secret,
            },
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()
        token = data.get("token") or data.get("access_token")
        if not token:
            raise KiwoomAPIError("Token response did not contain an access token")
        return str(token)

    def post(self, path: str, api_id: str, params: dict[str, Any], next_key: str = ""):
        requests = self._requests()
        response = requests.post(
            f"{self.settings.kiwoom_host}{path}",
            headers={
                "Content-Type": "application/json;charset=UTF-8",
                "authorization": f"Bearer {self.token}",
                "api-id": api_id,
                "cont-yn": "Y" if next_key else "N",
                "next-key": next_key,
            },
            json=params,
            timeout=10,
        )
        response.raise_for_status()
        return response

    def fetch_ranking(self, api_id: str, limit: int = 200) -> list[dict]:
        params = {"mrkt_tp": "000", "mang_stk_incls": "0", "stex_tp": "3"}
        next_key = ""
        rows: list[dict] = []
        while len(rows) < limit:
            response = self.post("/api/dostk/rkinfo", api_id, params, next_key=next_key)
            data = response.json()
            list_keys = [key for key, value in data.items() if isinstance(value, list)]
            if not list_keys or not data[list_keys[0]]:
                break
            rows.extend(data[list_keys[0]])
            next_key = response.headers.get("next-key", "")
            if response.headers.get("cont-yn", "N") != "Y" or not next_key:
                break
        return rows[:limit]

    def fetch_daily_chart(self, stock_code: str, base_date: str | None = None) -> list[dict]:
        base_date = base_date or date.today().strftime("%Y%m%d")
        response = self.post(
            "/api/dostk/chart",
            "ka10081",
            {"stk_cd": stock_code, "base_dt": base_date, "upd_stkpc_tp": "1"},
        )
        data = response.json()
        for key in ("stk_dt_pole_chart_qry", "list", "outputs", "gridData", "data"):
            if isinstance(data.get(key), list):
                return data[key]
        return []

    def fetch_investor_flow(self, stock_code: str, base_date: str) -> dict[str, float]:
        response = self.post(
            "/api/dostk/stkinfo",
            "ka10059",
            {"dt": base_date, "stk_cd": stock_code, "amt_qty_tp": "2", "trde_tp": "0", "unit_tp": "1"},
        )
        items = response.json().get("stk_invsr_orgn", [])
        if not items:
            return {"institution": 0.0, "foreign": 0.0}
        row = items[0]
        def n(value: object) -> float:
            try:
                return float(str(value or 0).replace(",", ""))
            except ValueError:
                return 0.0
        return {"institution": n(row.get("orgn")), "foreign": n(row.get("frgnr_invsr"))}
