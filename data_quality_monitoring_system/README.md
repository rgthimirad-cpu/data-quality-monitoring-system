# Data Quality Monitoring System

This is a complete Streamlit-based data quality monitoring project for an individual assignment.

## Features

- Upload any CSV dataset or use the built-in sample data.
- Monitor six data quality dimensions:
  - Completeness
  - Uniqueness
  - Validity
  - Consistency
  - Timeliness
  - Accuracy
- Generate weighted health scores and statuses.
- Create automated alerts for failed checks.
- Display a data health dashboard with charts and issue details.
- Export a data health report as CSV.
- Include a data governance framework document for the submission.

## How To Run

```bash
pip install -r requirements.txt
streamlit run app.py
```

## How To Deploy Like A Public Streamlit App

1. Upload this folder to a GitHub repository.
2. Go to Streamlit Community Cloud.
3. Choose the repository.
4. Set the main file path to `app.py`.
5. Deploy.

After deployment, Streamlit will give you a public link similar to your friend's app.

## Project Structure

```text
data_quality_monitoring_system/
  app.py
  requirements.txt
  README.md
  GOVERNANCE_FRAMEWORK.md
  dq_core/
    __init__.py
    checks.py
    rules.py
    reports.py
  sample_data/
    sales_orders_sample.csv
```

## Suggested Submission Explanation

This project implements an automated data quality monitoring system using rule-based checks. The system evaluates uploaded data against defined quality standards, calculates a health score, creates severity-based alerts, and presents results through an interactive dashboard. It also includes governance recommendations covering data ownership, stewardship, monitoring cadence, SLAs, and escalation.
