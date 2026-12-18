"""Check the source-specific parsing needed by the daily retrieval job."""

from datetime import date

from retrieval.fred import parse_csv
from retrieval.yahoo import parse_chart


def test_fred_preserves_negative_oil_price_and_skips_missing_rows() -> None:
    """Keep negative WTI spot observations and skip missing values."""
    csv_content = "observation_date,DCOILWTICO\n2020-04-20,-36.98\n2020-04-21,.\n"

    assert parse_csv(csv_content, "DCOILWTICO") == [(date(2020, 4, 20), -36.98)]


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
