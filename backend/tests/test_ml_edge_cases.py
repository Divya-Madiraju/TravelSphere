from app.services.ml_engine import (
    analyze_reviews_sentiment,
    detect_booking_fraud_anomalies,
    forecast_demand_and_revenue,
    predict_customer_churn_and_clv,
    recommend_items,
)


def test_ml_engines_handle_empty_and_small_inputs():
    assert recommend_items(["beach"], "budget", []) == []
    assert predict_customer_churn_and_clv([]) == []
    assert detect_booking_fraud_anomalies([]) == []
    empty_sent = analyze_reviews_sentiment([])
    assert empty_sent["total_reviews"] == 0

    short_fc = forecast_demand_and_revenue([{"month": "2026-12", "bookings": 20}], horizon_months=3)
    assert short_fc["used_baseline_history"] is True
    assert len(short_fc["forecast"]) == 3
