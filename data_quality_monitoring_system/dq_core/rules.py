DEFAULT_RULES = {
    "required_columns": [
        "order_id",
        "customer_email",
        "order_date",
        "delivery_date",
        "amount",
        "status",
        "region",
    ],
    "unique_columns": ["order_id"],
    "email_columns": ["customer_email"],
    "positive_number_columns": ["amount"],
    "date_order_rules": [
        {
            "start": "order_date",
            "end": "delivery_date",
            "description": "Delivery date should not be earlier than order date.",
        }
    ],
    "allowed_values": {
        "status": ["Pending", "Processing", "Delivered", "Cancelled", "Returned"],
        "region": ["North", "South", "East", "West", "Central"],
    },
    "freshness": {
        "column": "order_date",
        "max_age_days": 30,
    },
    "weights": {
        "Completeness": 0.22,
        "Uniqueness": 0.16,
        "Validity": 0.20,
        "Consistency": 0.16,
        "Timeliness": 0.14,
        "Accuracy": 0.12,
    },
}
