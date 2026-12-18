"""Shared HTTP and CSV operations for daily market observations."""

import csv
from datetime import date
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import Request, urlopen

Observation = tuple[date, float]


def fetch(url: str, timeout_seconds: float, *, user_agent: str) -> bytes:
    """Read an HTTP response with a bounded timeout."""
    request = Request(url, headers={"User-Agent": user_agent})
    with urlopen(request, timeout=timeout_seconds) as response:
        return response.read()


def write_csv(path: Path, column: str, observations: list[Observation]) -> None:
    """Atomically replace a CSV with observations sorted by date."""
    temporary_file = NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="", dir=path.parent, delete=False
    )
    temporary_path = Path(temporary_file.name)
    try:
        with temporary_file as csv_file:
            writer = csv.writer(csv_file)
            writer.writerow(("date", column))
            for observation_date, value in sorted(observations):
                writer.writerow((observation_date.isoformat(), value))
        temporary_path.replace(path)
    finally:
        temporary_path.unlink(missing_ok=True)
