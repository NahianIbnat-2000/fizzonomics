"""Pandera checks. A failed check stops the build: bad data never reaches Gold."""
from __future__ import annotations

import pandera.pandas as pa
from pandera.pandas import Check, Column, DataFrameSchema

prices_long = DataFrameSchema(
    {
        "series_id": Column(str, nullable=False),
        "source": Column(str, Check.isin(["BLS", "World Bank Pink Sheet", "USDA ERS"])),
        "period": Column("datetime64[ns]", nullable=False),
        "value": Column(float, Check.gt(0), nullable=True),   # prices and indexes are positive
        "preliminary": Column(bool),
        "raw_sha256": Column(str, nullable=True),
    },
    unique=["series_id", "period"],
    strict=False,
)

firm_quarters = DataFrameSchema(
    {
        "ticker": Column(str),
        "unit_id": Column(str),
        "vintage": Column(str, Check.isin(["first", "latest"])),
        "period_start": Column(str, Check.str_matches(r"^\d{4}-\d{2}-\d{2}$")),
        "period_end": Column(str, Check.str_matches(r"^\d{4}-\d{2}-\d{2}$")),
        "revenue": Column(float, Check.gt(0)),
        "cost_of_revenue": Column(float, Check.ge(0), nullable=True),
        "derived_q4": Column(bool),
    },
    unique=["unit_id", "vintage", "period_end"],
    checks=[Check(lambda d: (d["period_end"] > d["period_start"]).all(), error="period_end after start")],
    strict=False,
)

firm_panel = DataFrameSchema(
    {
        "gross_margin": Column(float, Check.in_range(-100, 100), nullable=True),
    },
    strict=False,
)
