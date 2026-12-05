"""
report_verifier.py
------------------
Pure-logic verification engine for uploaded cyber-incident CSV reports.
No Streamlit imports — this module is fully testable in isolation.

Checks performed
----------------
1. Missing fields       — required columns absent or blank
2. Duplicate records    — identical report_id OR near-identical row fingerprint
3. Invalid dates        — unparseable or out-of-plausible-range dates
4. Inconsistent values  — values outside the known enumerated sets
5. Unusual submission   — burst submissions, all-same timestamps, future dates

Status assignment
-----------------
Each ROW receives one of three statuses based on accumulated findings:

  VERIFIED      — zero issues detected on this row
  UNDER REVIEW  — one or more soft-warning issues detected
  SUSPICIOUS    — one or more hard-flag issues detected

Overall file status = most severe status present across all rows.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
⚠  DISCLAIMER
Automated checks flag statistical anomalies only.
A "Verified" status does NOT guarantee a report is genuine.
A "Suspicious" status does NOT prove fraud or misconduct.
All flagged items require human review before any action is taken.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional
import io

import pandas as pd
import numpy as np

# ── Enumerated domain values drawn from the reference dataset ─────────────────
VALID_AREA_TYPES         = {"Urban", "Semi-Urban", "Rural"}
VALID_ATTACK_TYPES       = {
    "Phishing", "UPI Fraud", "Fake Bank SMS", "Shopping Fraud",
    "Job Fraud", "Identity Theft", "Social Media Impersonation",
}
VALID_CONTACT_CHANNELS   = {
    "SMS", "Email", "Phone", "Website", "Social Media", "Messaging App",
}
VALID_RISK_LEVELS        = {"High", "Medium", "Low"}
VALID_RESOLUTION_STATUSES = {
    "Resolved", "In Progress", "Reported", "Referred",
}
VALID_VERIFICATION_STATUSES = {
    "Verified", "Under Review", "Duplicate", "Suspicious",
}

# Columns that must be present for the check to run
REQUIRED_COLUMNS = [
    "report_id", "report_date", "district", "area_type",
    "attack_type", "contact_channel", "estimated_loss_inr",
    "risk_level", "resolution_status",
]

# Date plausibility window
DATE_MIN = pd.Timestamp("2000-01-01")
DATE_MAX = pd.Timestamp.today() + pd.Timedelta(days=1)   # allow today

# Burst-submission threshold: more than this many rows sharing the exact same
# report_date is considered unusual (soft flag only)
BURST_THRESHOLD = 10

# Loss outlier: Z-score above this triggers a soft flag
LOSS_ZSCORE_THRESHOLD = 3.5


# ── Result types ──────────────────────────────────────────────────────────────

VERIFIED     = "Verified"
UNDER_REVIEW = "Under Review"
SUSPICIOUS   = "Suspicious"

# Severity map: used to pick the dominant status per row
_SEVERITY = {VERIFIED: 0, UNDER_REVIEW: 1, SUSPICIOUS: 2}


@dataclass
class CheckFinding:
    """A single issue found on a specific row."""
    row_index: int             # 0-based position in the uploaded file
    report_id: str
    check_name: str            # human-readable check category
    severity: str              # VERIFIED | UNDER_REVIEW | SUSPICIOUS
    detail: str                # concise description of the issue


@dataclass
class VerificationResult:
    """Full result of verifying one uploaded CSV."""
    total_rows: int            = 0
    missing_columns: list[str] = field(default_factory=list)
    parse_error: Optional[str] = None

    # Per-row status counts
    n_verified:     int = 0
    n_under_review: int = 0
    n_suspicious:   int = 0

    # Individual findings (one per issue per row)
    findings: list[CheckFinding] = field(default_factory=list)

    # Row-level annotated DataFrame (None if file couldn't be parsed)
    annotated_df: Optional[pd.DataFrame] = None

    # Summary per check category
    check_summary: dict[str, int] = field(default_factory=dict)

    @property
    def overall_status(self) -> str:
        if self.n_suspicious > 0:
            return SUSPICIOUS
        if self.n_under_review > 0:
            return UNDER_REVIEW
        return VERIFIED

    @property
    def total_issues(self) -> int:
        return len(self.findings)


# ── Internal helpers ──────────────────────────────────────────────────────────

def _rid(row: pd.Series) -> str:
    """Safe report_id extraction."""
    v = row.get("report_id", "")
    return str(v) if pd.notna(v) else "(no id)"


def _dominant_status(severities: list[str]) -> str:
    if not severities:
        return VERIFIED
    return max(severities, key=lambda s: _SEVERITY.get(s, 0))


# ══════════════════════════════════════════════════════════════════════════════
# Check 1 — Missing fields
# ══════════════════════════════════════════════════════════════════════════════

def _check_missing_fields(df: pd.DataFrame) -> list[CheckFinding]:
    findings: list[CheckFinding] = []
    check_cols = [c for c in REQUIRED_COLUMNS if c in df.columns]

    for idx, row in df.iterrows():
        blanks = [
            col for col in check_cols
            if pd.isna(row[col]) or str(row[col]).strip() == ""
        ]
        if blanks:
            severity = SUSPICIOUS if len(blanks) >= 3 else UNDER_REVIEW
            findings.append(CheckFinding(
                row_index=int(idx),
                report_id=_rid(row),
                check_name="Missing Fields",
                severity=severity,
                detail=f"Blank or null: {', '.join(blanks)}",
            ))
    return findings


# ══════════════════════════════════════════════════════════════════════════════
# Check 2 — Duplicate records
# ══════════════════════════════════════════════════════════════════════════════

def _check_duplicates(df: pd.DataFrame) -> list[CheckFinding]:
    findings: list[CheckFinding] = []

    # 2a. Exact duplicate report_id
    if "report_id" in df.columns:
        dup_ids = df["report_id"].duplicated(keep="first")
        for idx in df.index[dup_ids]:
            findings.append(CheckFinding(
                row_index=int(idx),
                report_id=_rid(df.loc[idx]),
                check_name="Duplicate Records",
                severity=SUSPICIOUS,
                detail="Duplicate report_id — exact match with another row",
            ))

    # 2b. Row fingerprint duplicate (same district + date + attack_type + loss)
    fingerprint_cols = [c for c in
        ["district", "report_date", "attack_type", "estimated_loss_inr"]
        if c in df.columns]
    if len(fingerprint_cols) >= 3:
        dup_rows = df.duplicated(subset=fingerprint_cols, keep="first")
        for idx in df.index[dup_rows]:
            # Only flag if not already flagged as exact-id duplicate
            already = any(
                f.row_index == int(idx) and f.check_name == "Duplicate Records"
                for f in findings
            )
            if not already:
                findings.append(CheckFinding(
                    row_index=int(idx),
                    report_id=_rid(df.loc[idx]),
                    check_name="Duplicate Records",
                    severity=UNDER_REVIEW,
                    detail=(
                        f"Near-duplicate: same {', '.join(fingerprint_cols)} "
                        "as another record"
                    ),
                ))
    return findings


# ══════════════════════════════════════════════════════════════════════════════
# Check 3 — Invalid dates
# ══════════════════════════════════════════════════════════════════════════════

def _check_dates(df: pd.DataFrame) -> list[CheckFinding]:
    findings: list[CheckFinding] = []
    if "report_date" not in df.columns:
        return findings

    dates = pd.to_datetime(df["report_date"], errors="coerce")
    today = pd.Timestamp.today().normalize()

    for idx, (raw_val, parsed) in enumerate(zip(df["report_date"], dates)):
        actual_idx = df.index[idx]
        row = df.loc[actual_idx]

        if pd.isna(parsed):
            findings.append(CheckFinding(
                row_index=int(actual_idx),
                report_id=_rid(row),
                check_name="Invalid Dates",
                severity=SUSPICIOUS,
                detail=f"Unparseable date value: '{raw_val}'",
            ))
        elif parsed > today:
            findings.append(CheckFinding(
                row_index=int(actual_idx),
                report_id=_rid(row),
                check_name="Invalid Dates",
                severity=SUSPICIOUS,
                detail=f"Future date: {parsed.date()} is after today ({today.date()})",
            ))
        elif parsed < DATE_MIN:
            findings.append(CheckFinding(
                row_index=int(actual_idx),
                report_id=_rid(row),
                check_name="Invalid Dates",
                severity=UNDER_REVIEW,
                detail=f"Implausibly early date: {parsed.date()}",
            ))
    return findings


# ══════════════════════════════════════════════════════════════════════════════
# Check 4 — Inconsistent values
# ══════════════════════════════════════════════════════════════════════════════

def _check_values(df: pd.DataFrame) -> list[CheckFinding]:
    findings: list[CheckFinding] = []

    enum_checks = [
        ("area_type",          VALID_AREA_TYPES,          UNDER_REVIEW),
        ("attack_type",        VALID_ATTACK_TYPES,         UNDER_REVIEW),
        ("contact_channel",    VALID_CONTACT_CHANNELS,     UNDER_REVIEW),
        ("risk_level",         VALID_RISK_LEVELS,          SUSPICIOUS),
        ("resolution_status",  VALID_RESOLUTION_STATUSES,  UNDER_REVIEW),
    ]

    for col, valid_set, severity in enum_checks:
        if col not in df.columns:
            continue
        for idx, row in df.iterrows():
            val = str(row[col]).strip() if pd.notna(row[col]) else ""
            if val and val not in valid_set:
                findings.append(CheckFinding(
                    row_index=int(idx),
                    report_id=_rid(row),
                    check_name="Inconsistent Values",
                    severity=severity,
                    detail=f"Column '{col}': unexpected value '{val}' "
                           f"(expected one of: {sorted(valid_set)})",
                ))

    # Numeric range check: estimated_loss_inr
    if "estimated_loss_inr" in df.columns:
        loss = pd.to_numeric(df["estimated_loss_inr"], errors="coerce")
        # Negative loss
        for idx in df.index[loss < 0]:
            findings.append(CheckFinding(
                row_index=int(idx),
                report_id=_rid(df.loc[idx]),
                check_name="Inconsistent Values",
                severity=SUSPICIOUS,
                detail=f"Negative estimated_loss_inr: {df.loc[idx, 'estimated_loss_inr']}",
            ))
        # Statistical outlier (Z-score)
        valid_loss = loss.dropna()
        if len(valid_loss) > 2 and valid_loss.std() > 0:
            z = (loss - valid_loss.mean()) / valid_loss.std()
            for idx in df.index[z.abs() > LOSS_ZSCORE_THRESHOLD]:
                if loss[idx] >= 0:   # negative already flagged above
                    findings.append(CheckFinding(
                        row_index=int(idx),
                        report_id=_rid(df.loc[idx]),
                        check_name="Inconsistent Values",
                        severity=UNDER_REVIEW,
                        detail=(
                            f"Unusual loss amount: ₹{loss[idx]:,.0f} "
                            f"(Z-score {z[idx]:.1f} — statistically extreme)"
                        ),
                    ))

    # repeat_report_flag must be 0 or 1
    if "repeat_report_flag" in df.columns:
        flag = pd.to_numeric(df["repeat_report_flag"], errors="coerce")
        for idx in df.index[~flag.isin([0, 1]) & flag.notna()]:
            findings.append(CheckFinding(
                row_index=int(idx),
                report_id=_rid(df.loc[idx]),
                check_name="Inconsistent Values",
                severity=UNDER_REVIEW,
                detail=(
                    f"repeat_report_flag = '{df.loc[idx, 'repeat_report_flag']}' "
                    "(expected 0 or 1)"
                ),
            ))

    return findings


# ══════════════════════════════════════════════════════════════════════════════
# Check 5 — Unusual submission patterns
# ══════════════════════════════════════════════════════════════════════════════

def _check_submission_patterns(df: pd.DataFrame) -> list[CheckFinding]:
    findings: list[CheckFinding] = []

    if "report_date" not in df.columns:
        return findings

    dates = pd.to_datetime(df["report_date"], errors="coerce")

    # 5a. Burst submissions: many rows sharing the exact same date
    date_counts = dates.value_counts()
    burst_dates = date_counts[date_counts > BURST_THRESHOLD].index

    for bd in burst_dates:
        burst_idx = df.index[dates == bd]
        for idx in burst_idx:
            findings.append(CheckFinding(
                row_index=int(idx),
                report_id=_rid(df.loc[idx]),
                check_name="Unusual Submission Patterns",
                severity=UNDER_REVIEW,
                detail=(
                    f"Burst submission: {date_counts[bd]} records share "
                    f"date {bd.date()} (threshold: >{BURST_THRESHOLD})"
                ),
            ))

    # 5b. All records submitted on the same single date (whole-file pattern)
    unique_dates = dates.dropna().nunique()
    if unique_dates == 1 and len(df) > 5:
        for idx in df.index:
            already = any(
                f.row_index == int(idx) and f.check_name == "Unusual Submission Patterns"
                for f in findings
            )
            if not already:
                findings.append(CheckFinding(
                    row_index=int(idx),
                    report_id=_rid(df.loc[idx]),
                    check_name="Unusual Submission Patterns",
                    severity=SUSPICIOUS,
                    detail=(
                        f"All {len(df)} records share identical date "
                        f"{dates.dropna().iloc[0].date()} — atypical for real submissions"
                    ),
                ))

    # 5c. High repeat-report-flag concentration (>40% of file)
    if "repeat_report_flag" in df.columns:
        flag = pd.to_numeric(df["repeat_report_flag"], errors="coerce").fillna(0)
        repeat_rate = (flag == 1).mean()
        if repeat_rate > 0.4 and len(df) > 5:
            repeat_idx = df.index[flag == 1]
            for idx in repeat_idx:
                findings.append(CheckFinding(
                    row_index=int(idx),
                    report_id=_rid(df.loc[idx]),
                    check_name="Unusual Submission Patterns",
                    severity=UNDER_REVIEW,
                    detail=(
                        f"High repeat-report density: {repeat_rate:.0%} of "
                        "records flagged as repeat submissions"
                    ),
                ))

    # 5d. District concentration: single district > 80% of records
    if "district" in df.columns:
        dist_counts = df["district"].value_counts(normalize=True)
        if dist_counts.iloc[0] > 0.80 and len(df) > 10:
            top_district = dist_counts.index[0]
            for idx in df.index[df["district"] == top_district]:
                findings.append(CheckFinding(
                    row_index=int(idx),
                    report_id=_rid(df.loc[idx]),
                    check_name="Unusual Submission Patterns",
                    severity=UNDER_REVIEW,
                    detail=(
                        f"Geographic concentration: {dist_counts.iloc[0]:.0%} of "
                        f"records are from '{top_district}'"
                    ),
                ))

    return findings


# ══════════════════════════════════════════════════════════════════════════════
# Public API
# ══════════════════════════════════════════════════════════════════════════════

def verify(source: "pd.DataFrame | io.IOBase | str") -> VerificationResult:
    """
    Run all five verification checks on a CSV source.

    Parameters
    ----------
    source : DataFrame, file-like object, or file path string.

    Returns
    -------
    VerificationResult with per-row statuses, findings, and summary.
    """
    result = VerificationResult()

    # ── Parse input ──────────────────────────────────────────────────────────
    if isinstance(source, pd.DataFrame):
        df = source.reset_index(drop=True)
    else:
        try:
            df = pd.read_csv(source, dtype=str).reset_index(drop=True)
        except Exception as exc:
            result.parse_error = str(exc)
            return result

    result.total_rows = len(df)

    # ── Check required columns ────────────────────────────────────────────────
    missing_cols = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    result.missing_columns = missing_cols
    # Still continue — check what we can

    # ── Run all five checks ───────────────────────────────────────────────────
    all_findings: list[CheckFinding] = []
    all_findings += _check_missing_fields(df)
    all_findings += _check_duplicates(df)
    all_findings += _check_dates(df)
    all_findings += _check_values(df)
    all_findings += _check_submission_patterns(df)
    result.findings = all_findings

    # ── Build per-row status ──────────────────────────────────────────────────
    row_severities: dict[int, list[str]] = {i: [] for i in range(len(df))}
    for f in all_findings:
        row_severities[f.row_index].append(f.severity)

    row_statuses = [
        _dominant_status(sev_list) for sev_list in row_severities.values()
    ]

    result.n_verified     = row_statuses.count(VERIFIED)
    result.n_under_review = row_statuses.count(UNDER_REVIEW)
    result.n_suspicious   = row_statuses.count(SUSPICIOUS)

    # ── Annotate DataFrame ────────────────────────────────────────────────────
    annotated = df.copy()
    annotated["_verification_status"] = row_statuses
    annotated["_issue_count"] = [len(row_severities[i]) for i in range(len(df))]
    annotated["_issues"] = [
        "; ".join(f.detail for f in all_findings if f.row_index == i) or "—"
        for i in range(len(df))
    ]
    result.annotated_df = annotated

    # ── Check summary ─────────────────────────────────────────────────────────
    summary: dict[str, int] = {}
    for f in all_findings:
        summary[f.check_name] = summary.get(f.check_name, 0) + 1
    result.check_summary = summary

    return result
