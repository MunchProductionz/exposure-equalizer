"""Retrieve adjusted daily closes for US listings from Yahoo Finance."""

import json
from datetime import UTC, date, datetime, time, timedelta
from urllib.parse import quote, urlencode

from retrieval.io import Observation, fetch


def download(
    symbol: str, start_date: date, end_date: date, timeout_seconds: float
) -> list[Observation]:
    """Fetch one ticker within the requested inclusive date range."""
    start = datetime.combine(start_date, time.min, UTC)
    stop = datetime.combine(end_date + timedelta(days=1), time.min, UTC)
    query = urlencode(
        {
            "period1": int(start.timestamp()),
            "period2": int(stop.timestamp()),
            "interval": "1d",
            "includeAdjustedClose": "true",
        }
    )
    ticker = quote(symbol, safe="")
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?{query}"
    content = fetch(url, timeout_seconds, user_agent="Mozilla/5.0")
    return parse_chart(content)


def parse_chart(content: bytes) -> list[Observation]:
    """Pair each trading date with its adjusted close and omit missing prices."""
    chart = json.loads(content)["chart"]
    if chart["error"] is not None:
        raise ValueError(f"Yahoo chart error: {chart['error']}")

    if not chart["result"]:
        raise ValueError("Yahoo returned no chart result")

    result = chart["result"][0]
    if result["meta"]["currency"] != "USD":
        raise ValueError("expected USD market data")
    prices = result["indicators"]["adjclose"][0]["adjclose"]
    observations: list[Observation] = []
    for timestamp, price in zip(result["timestamp"], prices, strict=True):
        if price is not None:
            trading_date = datetime.fromtimestamp(timestamp, UTC).date()
            observations.append((trading_date, float(price)))
    return observations
