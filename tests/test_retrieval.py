"""Check the source-specific parsing needed by the daily retrieval job."""

from datetime import date
from urllib.error import HTTPError

import pytest

from retrieval import fred
from retrieval.fred import parse_csv
from retrieval.yahoo import parse_chart


def test_fred_preserves_negative_oil_price_and_skips_missing_rows() -> None:
    """Keep negative WTI spot observations and skip missing values."""
    csv_content = "observation_date,DCOILWTICO\n2020-04-20,-36.98\n2020-04-21,.\n"

    assert parse_csv(csv_content, "DCOILWTICO") == [(date(2020, 4, 20), -36.98)]


def test_fred_falls_back_to_public_table(monkeypatch: pytest.MonkeyPatch) -> None:
    """Use the public table when graph CSV is forbidden and keep only in-range values."""
    def fetch(url: str, timeout_seconds: float, *, user_agent: str) -> bytes:
        """Simulate a forbidden graph export and an accessible table."""
        if "fredgraph.csv" in url:
            raise HTTPError(url, 403, "Forbidden", {}, None)
        assert url.endswith("/data/T10YIE")
        return b"<div>\n #2020-04-17| 1.15\n #2020-04-20| 1.08\n #2020-04-21| .\n</div>"

    monkeypatch.setattr(fred, "fetch", fetch)
    assert fred.download("T10YIE", date(2020, 4, 20), date(2020, 4, 21), 10) == [
        (date(2020, 4, 20), 1.08)
    ]


def test_yahoo_uses_adjusted_closes() -> None:
    """Select the adjusted series and skip null prices."""
    chart = b"""
    {"chart": {"error": null, "result": [{
      "meta": {"currency": "USD"},
      "timestamp": [1609770600, 1609857000],
      "indicators": {"quote": [{"close": [101, 102]}], "adjclose": [{"adjclose": [95, null]}]}
    }]}}
    """

    assert parse_chart(chart) == [(date(2021, 1, 4), 95.0)]
