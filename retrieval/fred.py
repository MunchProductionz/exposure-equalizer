"""Retrieve daily reference observations from FRED's public data endpoints."""

import csv
import re
from datetime import date
from io import StringIO
from urllib.error import HTTPError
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
    try:
        content = fetch(url, timeout_seconds, user_agent="curl/8.7.1")
    except HTTPError as error:
        if error.code != 403:
            raise
        url = f"https://fred.stlouisfed.org/data/{series_id}"
        table = fetch(url, timeout_seconds, user_agent="curl/8.7.1")
        return parse_data_table(table.decode("utf-8"), start_date, end_date)
    return parse_csv(content.decode("utf-8-sig"), series_id)


def parse_data_table(content: str, start_date: date, end_date: date) -> list[Observation]:
    """Read the dated values in FRED's published table page."""
    observations: list[Observation] = []
    row = r"^[ \t]*#(\d{4}-\d{2}-\d{2})\|[ \t]*(-?\d+(?:\.\d+)?)[ \t]*$"
    for match in re.finditer(row, content, re.MULTILINE):
        observation_date = date.fromisoformat(match[1])
        if start_date <= observation_date <= end_date:
            observations.append((observation_date, float(match[2])))
    return observations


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
