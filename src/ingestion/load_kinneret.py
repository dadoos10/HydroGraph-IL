"""Load, clean, and aggregate Kinneret (Sea of Galilee) water level data."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from loguru import logger

from utils.logging import configure_logging

RAW_COLUMN_MAP = {
    "Survey_Date": "survey_date",
    "Kinneret_Level": "kinneret_level",
}

PROCESSED_COLUMNS = ["year", "month", "month_start", "kinneret_level"]
AGGREGATION_METHOD = "last_reading_per_month"


def project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def resolve_path(env_key: str, default: str) -> Path:
    return project_root() / os.getenv(env_key, default)


def load_raw_kinneret(path: Path) -> pd.DataFrame:
    logger.info("Loading raw Kinneret data from {}", path)
    if not path.exists():
        raise FileNotFoundError(f"Raw Kinneret file not found: {path}")

    df = pd.read_csv(path)
    missing = set(RAW_COLUMN_MAP) - set(df.columns)
    if missing:
        raise ValueError(f"Missing expected columns: {sorted(missing)}")

    return df[list(RAW_COLUMN_MAP.keys())].rename(columns=RAW_COLUMN_MAP)


def clean_kinneret(df: pd.DataFrame) -> pd.DataFrame:
    cleaned = df.copy()
    cleaned["survey_date"] = pd.to_datetime(
        cleaned["survey_date"], dayfirst=True, errors="coerce"
    )
    cleaned["kinneret_level"] = pd.to_numeric(
        cleaned["kinneret_level"].astype(str).str.strip(), errors="coerce"
    )

    before = len(cleaned)
    cleaned = cleaned.dropna(subset=["survey_date", "kinneret_level"])
    dropped = before - len(cleaned)
    if dropped:
        logger.warning("Dropped {} rows with invalid date or level", dropped)

    cleaned = cleaned.sort_values("survey_date")
    cleaned = cleaned.drop_duplicates(subset=["survey_date"], keep="last")
    cleaned = cleaned.reset_index(drop=True)
    logger.info("Cleaned to {} daily rows", len(cleaned))
    return cleaned


def aggregate_kinneret_monthly(df: pd.DataFrame) -> pd.DataFrame:
    daily = df.copy()
    daily["year"] = daily["survey_date"].dt.year
    daily["month"] = daily["survey_date"].dt.month

    monthly = (
        daily.sort_values("survey_date")
        .groupby(["year", "month"], as_index=False)
        .tail(1)
        .copy()
    )
    monthly["month_start"] = pd.to_datetime(
        monthly["year"].astype(str) + "-" + monthly["month"].astype(str) + "-01"
    )
    monthly = monthly[PROCESSED_COLUMNS].sort_values("month_start").reset_index(drop=True)
    logger.info("Aggregated to {} monthly rows", len(monthly))
    return monthly


def save_processed_kinneret(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path, index=False, engine="pyarrow")
    logger.info("Wrote processed data to {}", path)


def write_kinneret_metadata(
    monthly_df: pd.DataFrame,
    path: Path,
    source_path: Path,
    raw_row_count: int,
    dropped_row_count: int,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    metadata = {
        "dataset": "kinneret",
        "source_file": str(source_path),
        "aggregation_method": AGGREGATION_METHOD,
        "raw_row_count": raw_row_count,
        "monthly_row_count": len(monthly_df),
        "dropped_row_count": dropped_row_count,
        "date_range": {
            "start": monthly_df["month_start"].min().date().isoformat(),
            "end": monthly_df["month_start"].max().date().isoformat(),
        },
        "columns": PROCESSED_COLUMNS,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
    path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    logger.info("Wrote metadata to {}", path)


def run_kinneret_ingestion(
    raw_path: Path | None = None,
    processed_path: Path | None = None,
    metadata_path: Path | None = None,
) -> pd.DataFrame:
    load_dotenv(project_root() / ".env")
    configure_logging()

    raw_path = raw_path or resolve_path("DATA_RAW_DIR", "data/raw") / "kineret.csv"
    processed_path = processed_path or resolve_path(
        "DATA_PROCESSED_DIR", "data/processed"
    ) / "kinneret.parquet"
    metadata_path = metadata_path or resolve_path(
        "DATA_METADATA_DIR", "data/metadata"
    ) / "kinneret.json"

    raw_df = load_raw_kinneret(raw_path)
    raw_row_count = len(raw_df)
    cleaned = clean_kinneret(raw_df)
    dropped_row_count = raw_row_count - len(cleaned)
    monthly = aggregate_kinneret_monthly(cleaned)

    save_processed_kinneret(monthly, processed_path)
    write_kinneret_metadata(
        monthly,
        metadata_path,
        raw_path,
        raw_row_count=raw_row_count,
        dropped_row_count=dropped_row_count,
    )
    return monthly


if __name__ == "__main__":
    run_kinneret_ingestion()
