"""Retrieve daily reference observations from FRED graph CSV."""

import csv
from datetime import date
from io import StringIO
from urllib.parse import urlencode

from retrieval.io import Observation, fetch


def download(
    series_id: str, start_date: date, end_date: date, timeout_seconds: float
) -> list[Observation]:
    """Fetch one FRED series within the requested inclusive date range."""
    query = urlencode(
        {"id": series_id, "cosd": start_date.isoformat(), "coed": end_date.isoformat()}
    )
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?{query}"
    content = fetch(url, timeout_seconds, user_agent="curl/8.7.1")
    return parse_csv(content.decode("utf-8-sig"), series_id)


def parse_csv(content: str, series_id: str) -> list[Observation]:
    """Parse dated numeric values and omit FRED's missing observations."""
    reader = csv.DictReader(StringIO(content))
    if reader.fieldnames != ["observation_date", series_id]:
        raise ValueError("unexpected FRED CSV header")

    observations: list[Observation] = []
    for row in reader:
        value = row[series_id]
        if value is None:
            raise ValueError("FRED CSV row is missing its value column")
        value = value.strip()
        if value in {"", "."}:
            continue
        observation_date = date.fromisoformat(row["observation_date"])
        observations.append((observation_date, float(value)))
    return observations
