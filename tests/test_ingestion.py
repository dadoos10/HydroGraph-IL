from pathlib import Path

import pandas as pd
import pytest

from ingestion.load_kinneret import (
    PROCESSED_COLUMNS,
    aggregate_kinneret_monthly,
    clean_kinneret,
    load_raw_kinneret,
    run_kinneret_ingestion,
    write_kinneret_metadata,
)

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def test_load_raw_kinneret_reads_expected_columns():
    df = load_raw_kinneret(FIXTURES_DIR / "kinneret_sample.csv")
    assert list(df.columns) == ["survey_date", "kinneret_level"]
    assert len(df) == 6


def test_clean_kinneret_parses_day_first_dates_and_strips_levels():
    raw = load_raw_kinneret(FIXTURES_DIR / "kinneret_sample.csv")
    cleaned = clean_kinneret(raw)

    assert cleaned["survey_date"].isna().sum() == 0
    assert cleaned["kinneret_level"].dtype == "float64"
    assert cleaned.iloc[0]["kinneret_level"] == pytest.approx(-212.5)


def test_aggregate_kinneret_monthly_uses_last_reading_per_month():
    raw = load_raw_kinneret(FIXTURES_DIR / "kinneret_sample.csv")
    cleaned = clean_kinneret(raw)
    monthly = aggregate_kinneret_monthly(cleaned)

    assert list(monthly.columns) == PROCESSED_COLUMNS
    assert len(monthly) == 2

    may = monthly[monthly["month"] == 5].iloc[0]
    june = monthly[monthly["month"] == 6].iloc[0]

    assert may["kinneret_level"] == pytest.approx(-212.58)
    assert june["kinneret_level"] == pytest.approx(-212.655)
    assert str(may["month_start"].date()) == "2026-05-01"
    assert str(june["month_start"].date()) == "2026-06-01"


def test_write_kinneret_metadata_writes_expected_keys(tmp_path):
    raw = load_raw_kinneret(FIXTURES_DIR / "kinneret_sample.csv")
    cleaned = clean_kinneret(raw)
    monthly = aggregate_kinneret_monthly(cleaned)
    metadata_path = tmp_path / "kinneret.json"

    write_kinneret_metadata(
        monthly,
        metadata_path,
        FIXTURES_DIR / "kinneret_sample.csv",
        raw_row_count=len(raw),
        dropped_row_count=0,
    )

    content = metadata_path.read_text(encoding="utf-8")
    assert "aggregation_method" in content
    assert "monthly_row_count" in content
    assert "date_range" in content


@pytest.mark.integration
def test_run_kinneret_ingestion_on_project_data(tmp_path):
    project_root = Path(__file__).resolve().parents[1]
    raw_path = project_root / "data" / "raw" / "kineret.csv"
    if not raw_path.exists():
        pytest.skip("Production kineret.csv not available")

    processed_path = tmp_path / "kinneret.parquet"
    metadata_path = tmp_path / "kinneret.json"

    monthly = run_kinneret_ingestion(
        raw_path=raw_path,
        processed_path=processed_path,
        metadata_path=metadata_path,
    )

    assert processed_path.exists()
    assert metadata_path.exists()
    assert len(monthly) > 700
    assert monthly["kinneret_level"].isna().sum() == 0
