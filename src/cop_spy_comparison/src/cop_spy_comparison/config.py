"""Validate the settings used by the COP and SPY comparison."""

from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from exposure_equalizer.config import SeriesId


class RateDollarConfig(BaseModel):
    """Settings for the separate rate and dollar comparison."""

    model_config = ConfigDict(extra="forbid", strict=True)

    ief_symbol: SeriesId
    uup_symbol: SeriesId
    report_path: str = Field(min_length=1)


class CombinedConfig(BaseModel):
    """Settings for the combined hedge comparison."""

    model_config = ConfigDict(extra="forbid", strict=True)

    report_path: str = Field(min_length=1)
    max_condition_number: float = Field(ge=1, allow_inf_nan=False)


class PureFactorConfig(BaseModel):
    """Settings for the oil-constrained pure-factor comparison."""

    model_config = ConfigDict(extra="forbid", strict=True)

    oil_symbol: SeriesId
    report_path: str = Field(min_length=1)


class MacroFactorConfig(BaseModel):
    """Settings for the credit, inflation compensation, and volatility comparison."""

    model_config = ConfigDict(extra="forbid", strict=True)

    credit_series: SeriesId
    inflation_series: SeriesId
    volatility_series: SeriesId
    credit_symbol: SeriesId
    inflation_symbol: SeriesId
    volatility_symbol: SeriesId
    report_path: str = Field(min_length=1)
    gross_caps: list[Annotated[float, Field(ge=0, allow_inf_nan=False)]] | None = None
    html_report_path: str | None = Field(default=None, min_length=1)

    @model_validator(mode="after")
    def validate_gross_caps(self) -> Self:
        """Require distinct gross caps so each policy has a unique target."""
        if self.gross_caps is not None and len(set(self.gross_caps)) != len(self.gross_caps):
            raise ValueError("gross caps must be distinct")
        return self

    @property
    def references(self) -> tuple[str, str, str]:
        """Return the additional references in regression order."""
        return self.credit_series, self.inflation_series, self.volatility_series

    @property
    def symbols(self) -> tuple[str, str, str]:
        """Return the starting funds in driver order."""
        return self.credit_symbol, self.inflation_symbol, self.volatility_symbol


class ComparisonConfig(BaseModel):
    """Settings for the walk-forward comparison and its report."""

    model_config = ConfigDict(extra="forbid", strict=True)

    cop_symbol: SeriesId
    spy_symbol: SeriesId
    peer_symbols: list[SeriesId] = Field(min_length=2, max_length=2)
    oil_series: SeriesId
    market_series: SeriesId
    yield_series: SeriesId
    dollar_series: SeriesId
    cash_series: SeriesId
    lookback_years: int = Field(ge=1)
    trading_cost_bps: float = Field(ge=0, allow_inf_nan=False)
    annual_borrow_cost_bps: float = Field(ge=0, allow_inf_nan=False)
    coefficient_floor: float = Field(gt=0, allow_inf_nan=False)
    report_path: str = Field(min_length=1)
    rate_dollar: RateDollarConfig | None = None
    combined: CombinedConfig | None = None
    pure_factor: PureFactorConfig | None = None
    macro_factors: MacroFactorConfig | None = None

    @model_validator(mode="after")
    def validate_symbols(self) -> Self:
        """Require distinct tradable symbols and distinct reference series."""
        tradables = [self.cop_symbol, self.spy_symbol, *self.peer_symbols]
        if self.rate_dollar is not None:
            tradables.extend((self.rate_dollar.ief_symbol, self.rate_dollar.uup_symbol))
        if self.pure_factor is not None:
            tradables.append(self.pure_factor.oil_symbol)
        references = [
            self.oil_series,
            self.market_series,
            self.yield_series,
            self.dollar_series,
            self.cash_series,
        ]
        if self.macro_factors is not None:
            tradables.extend(self.macro_factors.symbols)
            references.extend(self.macro_factors.references)
        if len(set(tradables)) != len(tradables):
            raise ValueError("tradable symbols must be distinct")
        if len(set(references)) != len(references):
            raise ValueError("reference series must be distinct")
        if set(tradables).intersection(references):
            raise ValueError("tradable and reference identifiers must be distinct")
        return self
