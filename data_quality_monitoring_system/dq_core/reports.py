from __future__ import annotations

import pandas as pd


def build_alerts(result_df: pd.DataFrame) -> pd.DataFrame:
    if result_df.empty:
        return pd.DataFrame(columns=["severity", "dimension", "alert"])

    alerts = result_df[result_df["failed_rows"] > 0].copy()
    alerts["alert"] = alerts.apply(
        lambda row: f"{row['severity']} severity: {row['message']}",
        axis=1,
    )
    return alerts[["severity", "dimension", "check_name", "failed_rows", "alert"]]


def build_recommendations(result_df: pd.DataFrame) -> list[str]:
    if result_df.empty:
        return ["No data quality issues detected. Continue scheduled monitoring."]

    recommendations = []
    weak_dimensions = result_df.groupby("dimension")["score"].mean()
    for dimension, score in weak_dimensions.items():
        if score < 80:
            recommendations.append(
                f"Immediate action required for {dimension}: assign a data steward and perform root-cause analysis."
            )
        elif score < 95:
            recommendations.append(
                f"Improve {dimension}: add validation rules at data entry or pipeline ingestion."
            )

    if not recommendations:
        recommendations.append("Quality is strong. Maintain weekly monitoring and monthly governance review.")

    return recommendations
