from __future__ import annotations

from typing import Iterable, Optional

from src.models import MarketSignals


def _number(value: object) -> Optional[float]:
    if value is None:
        return None
    text = str(value).strip().replace(",", "").replace("+", "")
    if not text:
        return None
    try:
        return abs(float(text))
    except ValueError:
        return None


def _mean(values: list[float]) -> Optional[float]:
    return sum(values) / len(values) if values else None


def _rsi(closes: list[float], window: int = 14) -> Optional[float]:
    if len(closes) <= window:
        return None
    changes = [b - a for a, b in zip(closes[-window - 1 : -1], closes[-window:])]
    gains = [max(change, 0.0) for change in changes]
    losses = [max(-change, 0.0) for change in changes]
    avg_gain = _mean(gains) or 0.0
    avg_loss = _mean(losses) or 0.0
    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def _mfi(highs: list[float], lows: list[float], closes: list[float], volumes: list[float], window: int = 14) -> Optional[float]:
    if len(closes) <= window:
        return None
    typical = [(h + l + c) / 3 for h, l, c in zip(highs, lows, closes)]
    positive = 0.0
    negative = 0.0
    start = len(typical) - window
    for idx in range(start, len(typical)):
        if idx == 0:
            continue
        flow = typical[idx] * volumes[idx]
        if typical[idx] > typical[idx - 1]:
            positive += flow
        elif typical[idx] < typical[idx - 1]:
            negative += flow
    if negative == 0:
        return 100.0 if positive > 0 else 50.0
    ratio = positive / negative
    return 100 - (100 / (1 + ratio))


def _obv(closes: list[float], volumes: list[float]) -> list[float]:
    if not closes:
        return []
    values = [0.0]
    for idx in range(1, len(closes)):
        current = values[-1]
        if closes[idx] > closes[idx - 1]:
            current += volumes[idx]
        elif closes[idx] < closes[idx - 1]:
            current -= volumes[idx]
        values.append(current)
    return values


def analyze_market(rows: Iterable[dict]) -> MarketSignals:
    prepared = []
    for row in rows:
        close = _number(row.get("close") or row.get("cur_prc"))
        high = _number(row.get("high") or row.get("high_pric"))
        low = _number(row.get("low") or row.get("low_pric"))
        volume = _number(row.get("volume") or row.get("trde_qty"))
        if None in (close, high, low, volume):
            continue
        prepared.append(
            {
                "date": str(row.get("date") or row.get("dt") or ""),
                "close": close,
                "high": high,
                "low": low,
                "volume": volume,
            }
        )

    prepared.sort(key=lambda row: row["date"])
    if not prepared:
        return MarketSignals(None, None, None, None, None, None, None, None)

    closes = [row["close"] for row in prepared]
    highs = [row["high"] for row in prepared]
    lows = [row["low"] for row in prepared]
    volumes = [row["volume"] for row in prepared]

    sma20 = _mean(closes[-20:]) if len(closes) >= 20 else None
    gap = ((closes[-1] - sma20) / sma20 * 100) if sma20 not in (None, 0) else None
    obv_series = _obv(closes, volumes)
    obv_rising = None if len(obv_series) < 2 else obv_series[-1] > obv_series[-2]

    volume_oscillator = None
    if len(volumes) >= 20:
        v5 = _mean(volumes[-5:])
        v20 = _mean(volumes[-20:])
        if v20 not in (None, 0):
            volume_oscillator = (v5 - v20) / v20 * 100

    return MarketSignals(
        close=closes[-1],
        sma20=sma20,
        price_gap_to_sma20_pct=gap,
        obv=obv_series[-1] if obv_series else None,
        obv_rising=obv_rising,
        mfi14=_mfi(highs, lows, closes, volumes),
        rsi14=_rsi(closes),
        volume_oscillator_pct=volume_oscillator,
    )
