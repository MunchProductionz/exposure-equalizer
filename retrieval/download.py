"""Download and publish the configured daily market datasets."""

from dataclasses import dataclass
from datetime import date
from http.client import HTTPException
from math import isfinite
from pathlib import Path

from exposure_equalizer.config import RetrievalConfig

from retrieval import fred, yahoo
from retrieval.io import Observation, write_csv


@dataclass(frozen=True)
class DownloadedSeries:
    """A downloaded series and its CSV layout."""

    path: Path
    column: str
    observations: list[Observation]


def retrieve_data(config: RetrievalConfig, output_dir: Path) -> int:
    """Retrieve every configured dataset and return the number written."""
    datasets: list[DownloadedSeries] = []
    sources = (
        ("fred", "value", config.fred_series, fred.download),
        ("yahoo", "adjusted_close", config.yahoo_symbols, yahoo.download),
    )
    for provider, column, identifiers, download in sources:
        for identifier in dict.fromkeys(identifiers):
            try:
                observations = download(
                    identifier,
                    config.start_date,
                    config.end_date,
                    config.timeout_seconds,
                )
                _validate_observations(observations, config)
            except (
                OSError,
                HTTPException,
                ValueError,
                KeyError,
                IndexError,
                TypeError,
                OverflowError,
            ) as error:
                raise ValueError(f"{provider}/{identifier}: {error}") from error
            path = Path(provider) / f"{identifier}.csv"
            datasets.append(DownloadedSeries(path, column, observations))

    for dataset in datasets:
        destination = output_dir / dataset.path
        destination.parent.mkdir(parents=True, exist_ok=True)
        write_csv(destination, dataset.column, dataset.observations)
    return len(datasets)


def _validate_observations(
    observations: list[Observation], config: RetrievalConfig
) -> None:
    """Check that the series has unique in-range dates and finite values."""
    if not observations:
        raise ValueError("no observations returned")

    dates: set[date] = set()
    for observation_date, value in observations:
        if not config.start_date <= observation_date <= config.end_date:
            raise ValueError(f"out-of-range date {observation_date}")
        if observation_date in dates:
            raise ValueError(f"duplicate date {observation_date}")
        if not isfinite(value):
            raise ValueError(f"non-finite value on {observation_date}")
        dates.add(observation_date)
