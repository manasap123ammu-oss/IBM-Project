"""
data_loader.py
--------------
Responsible for locating, loading, cleaning, and reporting on the
cyber-incident CSV dataset.  The original file is NEVER modified —
all transformations are applied to an in-memory copy only.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import pandas as pd

# ── Constants ─────────────────────────────────────────────────────────────────

DATA_DIR = Path(__file__).parent / "data"
CSV_FILENAME = "cyber_incident_synthetic_karnataka_500.csv"

# Column that holds report dates; tried in order until one parses cleanly
DATE_COLUMN = "report_date"

# Columns that must exist in a valid file
REQUIRED_COLUMNS: list[str] = [
    "report_id",
    "report_date",
    "state",
    "district",
    "area_type",
    "attack_type",
    "attack_method",
    "contact_channel",
    "estimated_loss_inr",
    "evidence_type",
    "verification_status",
    "risk_level",
    "resolution_status",
    "repeat_report_flag",
]

# Categorical columns: unexpected blanks are filled with "Unknown"
CATEGORICAL_FILL = [
    "area_type",
    "attack_type",
    "attack_method",
    "contact_channel",
    "evidence_type",
    "verification_status",
    "risk_level",
    "resolution_status",
]

# Numeric columns: unexpected blanks are filled with 0
NUMERIC_FILL = ["estimated_loss_inr", "repeat_report_flag"]


# ── Data-quality report ───────────────────────────────────────────────────────

@dataclass
class DataQualityReport:
    """Captures loading stats and quality diagnostics without touching raw data."""
    csv_path: str
    total_records: int = 0
    total_columns: int = 0
    missing_before: pd.Series = field(default_factory=pd.Series)
    missing_after: pd.Series = field(default_factory=pd.Series)
    bad_dates_fixed: int = 0
    load_error: Optional[str] = None

    @property
    def total_missing_before(self) -> int:
        return int(self.missing_before.sum())

    @property
    def total_missing_after(self) -> int:
        return int(self.missing_after.sum())


# ── Core loader ───────────────────────────────────────────────────────────────

def _resolve_path(override: Optional[str] = None) -> Path:
    """Return the CSV path: explicit override > DATA_DIR default."""
    if override:
        p = Path(override)
    else:
        p = DATA_DIR / CSV_FILENAME
    if not p.exists():
        raise FileNotFoundError(
            f"CSV not found at '{p}'.  "
            f"Place '{CSV_FILENAME}' inside the 'data/' folder."
        )
    return p


def load_data(override_path: Optional[str] = None) -> tuple[pd.DataFrame, DataQualityReport]:
    """
    Load, validate, and clean the cyber-incident CSV.

    Parameters
    ----------
    override_path : str, optional
        Absolute path to the CSV file.  When omitted the file is read
        from ``data/cyber_incident_synthetic_karnataka_500.csv``.

    Returns
    -------
    df : pd.DataFrame
        Cleaned copy — original file is never written back.
    report : DataQualityReport
        Diagnostics collected during loading.
    """
    csv_path = _resolve_path(override_path)
    qr = DataQualityReport(csv_path=str(csv_path))

    # ── 1. Read raw (no date parsing yet — we handle it ourselves) ────────────
    try:
        raw = pd.read_csv(csv_path, dtype=str)  # all str avoids silent coercions
    except Exception as exc:
        qr.load_error = str(exc)
        return pd.DataFrame(), qr

    # ── 2. Validate required columns ─────────────────────────────────────────
    missing_cols = [c for c in REQUIRED_COLUMNS if c not in raw.columns]
    if missing_cols:
        qr.load_error = f"Missing required columns: {missing_cols}"
        return pd.DataFrame(), qr

    df = raw.copy()
    qr.total_records = len(df)
    qr.total_columns = len(df.columns)

    # ── 3. Snapshot missing values BEFORE cleaning ────────────────────────────
    qr.missing_before = df.isnull().sum()

    # ── 4. Parse dates robustly (mixed / bad formats become NaT) ─────────────
    df[DATE_COLUMN] = pd.to_datetime(df[DATE_COLUMN], errors="coerce", dayfirst=False)
    bad_dates = df[DATE_COLUMN].isna().sum()
    qr.bad_dates_fixed = int(bad_dates)
    # Fill unparseable dates with today so downstream code never crashes
    df[DATE_COLUMN] = df[DATE_COLUMN].fillna(pd.Timestamp.today().normalize())

    # ── 5. Derive time-helper columns ─────────────────────────────────────────
    df["year_month"] = df[DATE_COLUMN].dt.to_period("M").astype(str)
    df["year"] = df[DATE_COLUMN].dt.year.astype(int)

    # ── 6. Coerce numerics ────────────────────────────────────────────────────
    for col in NUMERIC_FILL:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    df["estimated_loss_inr"] = df["estimated_loss_inr"].astype(float)
    df["repeat_report_flag"] = df["repeat_report_flag"].astype(int)

    # ── 7. Fill categorical blanks ────────────────────────────────────────────
    for col in CATEGORICAL_FILL:
        df[col] = df[col].fillna("Unknown").str.strip()

    # ── 8. Snapshot missing values AFTER cleaning ─────────────────────────────
    qr.missing_after = df.isnull().sum()

    return df, qr
