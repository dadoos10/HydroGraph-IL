from pathlib import Path

import pytest

from ingestion.load_salt_sea import (
    PROCESSED_COLUMNS,
    aggregate_salt_sea_monthly,
    clean_salt_sea,
    load_raw_salt_sea,
    run_salt_sea_ingestion,
    write_salt_sea_metadata,
)

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def test_load_raw_salt_sea_reads_hebrew_columns():
    df = load_raw_salt_sea(FIXTURES_DIR / "salt_sea_sample.csv")
    assert list(df.columns) == ["survey_date", "salt_sea_level"]
    assert len(df) == 5


def test_clean_salt_sea_parses_day_first_dates_and_strips_levels():
    raw = load_raw_salt_sea(FIXTURES_DIR / "salt_sea_sample.csv")
    cleaned = clean_salt_sea(raw)

    assert cleaned["survey_date"].isna().sum() == 0
    assert cleaned["salt_sea_level"].dtype == "float64"
    assert cleaned.iloc[0]["salt_sea_level"] == pytest.approx(-440.79)


def test_aggregate_salt_sea_monthly_uses_last_reading_per_month():
    raw = load_raw_salt_sea(FIXTURES_DIR / "salt_sea_sample.csv")
    cleaned = clean_salt_sea(raw)
    monthly = aggregate_salt_sea_monthly(cleaned)

    assert list(monthly.columns) == PROCESSED_COLUMNS
    assert len(monthly) == 2

    may = monthly[monthly["month"] == 5].iloc[0]
    june = monthly[monthly["month"] == 6].iloc[0]

    assert may["salt_sea_level"] == pytest.approx(-440.88)
    assert june["salt_sea_level"] == pytest.approx(-441.0)
    assert str(may["month_start"].date()) == "2026-05-01"
    assert str(june["month_start"].date()) == "2026-06-01"


def test_write_salt_sea_metadata_writes_expected_keys(tmp_path):
    raw = load_raw_salt_sea(FIXTURES_DIR / "salt_sea_sample.csv")
    cleaned = clean_salt_sea(raw)
    monthly = aggregate_salt_sea_monthly(cleaned)
    metadata_path = tmp_path / "salt_sea.json"

    write_salt_sea_metadata(
        monthly,
        metadata_path,
        FIXTURES_DIR / "salt_sea_sample.csv",
        raw_row_count=len(raw),
        dropped_row_count=0,
    )

    content = metadata_path.read_text(encoding="utf-8")
    assert "aggregation_method" in content
    assert "monthly_row_count" in content
    assert "date_range" in content


@pytest.mark.integration
def test_run_salt_sea_ingestion_on_project_data(tmp_path):
    project_root = Path(__file__).resolve().parents[1]
    raw_path = project_root / "data" / "raw" / "salt_sea.csv"
    if not raw_path.exists():
        pytest.skip("Production salt_sea.csv not available")

    processed_path = tmp_path / "salt_sea.parquet"
    metadata_path = tmp_path / "salt_sea.json"

    monthly = run_salt_sea_ingestion(
        raw_path=raw_path,
        processed_path=processed_path,
        metadata_path=metadata_path,
    )

    assert processed_path.exists()
    assert metadata_path.exists()
    assert len(monthly) > 500
    assert monthly["salt_sea_level"].isna().sum() == 0
