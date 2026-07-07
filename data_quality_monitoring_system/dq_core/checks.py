from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime

import pandas as pd


EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


@dataclass
class CheckResult:
    dimension: str
    check_name: str
    score: float
    failed_rows: int
    total_rows: int
    severity: str
    message: str

    @property
    def status(self) -> str:
        if self.score >= 95:
            return "Healthy"
        if self.score >= 80:
            return "Warning"
        return "Critical"

    def as_dict(self) -> dict:
        return {
            "dimension": self.dimension,
            "check_name": self.check_name,
            "score": round(float(self.score), 2),
            "failed_rows": int(self.failed_rows),
            "total_rows": int(self.total_rows),
            "severity": self.severity,
            "status": self.status,
            "message": self.message,
        }


def _score(total_rows: int, failed_rows: int) -> float:
    if total_rows == 0:
        return 100.0
    passed = max(total_rows - failed_rows, 0)
    return (passed / total_rows) * 100


def _severity(score: float) -> str:
    if score >= 95:
        return "Low"
    if score >= 80:
        return "Medium"
    return "High"


def run_quality_checks(df: pd.DataFrame, rules: dict) -> tuple[pd.DataFrame, dict]:
    results: list[CheckResult] = []
    total_rows = int(len(df))

    for column in rules.get("required_columns", []):
        if column not in df.columns:
            results.append(
                CheckResult(
                    "Completeness",
                    f"Required column: {column}",
                    0,
                    total_rows,
                    total_rows,
                    "High",
                    f"Missing required column '{column}'.",
                )
            )
            continue

        failed = int(df[column].isna().sum() + (df[column].astype(str).str.strip() == "").sum())
        score = _score(total_rows, failed)
        results.append(
            CheckResult(
                "Completeness",
                f"Missing values in {column}",
                score,
                failed,
                total_rows,
                _severity(score),
                f"{failed} rows have missing values in '{column}'.",
            )
        )

    for column in rules.get("unique_columns", []):
        if column in df.columns:
            failed = int(df[column].duplicated(keep=False).sum())
            score = _score(total_rows, failed)
            results.append(
                CheckResult(
                    "Uniqueness",
                    f"Duplicate values in {column}",
                    score,
                    failed,
                    total_rows,
                    _severity(score),
                    f"{failed} rows contain duplicate '{column}' values.",
                )
            )

    for column in rules.get("email_columns", []):
        if column in df.columns:
            valid = df[column].fillna("").astype(str).str.match(EMAIL_PATTERN)
            failed = int((~valid).sum())
            score = _score(total_rows, failed)
            results.append(
                CheckResult(
                    "Validity",
                    f"Email format in {column}",
                    score,
                    failed,
                    total_rows,
                    _severity(score),
                    f"{failed} rows have invalid email format in '{column}'.",
                )
            )

    for column in rules.get("positive_number_columns", []):
        if column in df.columns:
            numeric = pd.to_numeric(df[column], errors="coerce")
            failed = int(((numeric.isna()) | (numeric <= 0)).sum())
            score = _score(total_rows, failed)
            results.append(
                CheckResult(
                    "Accuracy",
                    f"Positive numeric value in {column}",
                    score,
                    failed,
                    total_rows,
                    _severity(score),
                    f"{failed} rows have non-positive or invalid values in '{column}'.",
                )
            )

    for column, allowed in rules.get("allowed_values", {}).items():
        if column in df.columns:
            failed = int((~df[column].isin(allowed)).sum())
            score = _score(total_rows, failed)
            results.append(
                CheckResult(
                    "Validity",
                    f"Allowed values in {column}",
                    score,
                    failed,
                    total_rows,
                    _severity(score),
                    f"{failed} rows contain values outside the approved list for '{column}'.",
                )
            )

    for rule in rules.get("date_order_rules", []):
        start_col = rule["start"]
        end_col = rule["end"]
        if start_col in df.columns and end_col in df.columns:
            start = pd.to_datetime(df[start_col], errors="coerce")
            end = pd.to_datetime(df[end_col], errors="coerce")
            failed = int(((start.isna()) | (end.isna()) | (end < start)).sum())
            score = _score(total_rows, failed)
            results.append(
                CheckResult(
                    "Consistency",
                    f"{end_col} after {start_col}",
                    score,
                    failed,
                    total_rows,
                    _severity(score),
                    f"{failed} rows violate date sequence rule: {rule.get('description', '')}",
                )
            )

    freshness = rules.get("freshness", {})
    freshness_column = freshness.get("column")
    if freshness_column in df.columns:
        max_age_days = int(freshness.get("max_age_days", 30))
        dates = pd.to_datetime(df[freshness_column], errors="coerce")
        today = pd.Timestamp(datetime.now().date())
        failed = int(((dates.isna()) | ((today - dates).dt.days > max_age_days)).sum())
        score = _score(total_rows, failed)
        results.append(
            CheckResult(
                "Timeliness",
                f"Freshness of {freshness_column}",
                score,
                failed,
                total_rows,
                _severity(score),
                f"{failed} rows are older than {max_age_days} days or have invalid dates.",
            )
        )

    result_df = pd.DataFrame([result.as_dict() for result in results])
    summary = summarize_quality(result_df, rules.get("weights", {}), total_rows)
    return result_df, summary


def summarize_quality(result_df: pd.DataFrame, weights: dict, total_rows: int) -> dict:
    if result_df.empty:
        return {
            "overall_score": 100.0,
            "status": "Healthy",
            "row_count": int(total_rows),
            "critical_alerts": 0,
            "warning_alerts": 0,
        }

    dimension_scores = result_df.groupby("dimension")["score"].mean().to_dict()
    weighted_total = 0.0
    used_weight = 0.0

    for dimension, score in dimension_scores.items():
        weight = float(weights.get(dimension, 1 / max(len(dimension_scores), 1)))
        weighted_total += float(score) * weight
        used_weight += weight

    overall_score = weighted_total / used_weight if used_weight else 100.0
    if overall_score >= 95:
        status = "Healthy"
    elif overall_score >= 80:
        status = "Warning"
    else:
        status = "Critical"

    return {
        "overall_score": round(float(overall_score), 2),
        "status": status,
        "row_count": int(total_rows),
        "critical_alerts": int((result_df["severity"] == "High").sum()),
        "warning_alerts": int((result_df["severity"] == "Medium").sum()),
    }
