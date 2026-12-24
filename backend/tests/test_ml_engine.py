from app.services.ml_engine import (
    analyze_reviews_sentiment,
    detect_booking_fraud_anomalies,
    forecast_demand_and_revenue,
    predict_customer_churn_and_clv,
    recommend_items,
)


def test_demand_and_revenue_forecasting():
    series = [{"month": f"2025-{m:02d}", "bookings": 50 + m * 3 + (10 if m in (6, 7, 12) else 0), "revenue": 15000 + m * 1200} for m in range(1, 13)]
    series += [{"month": f"2026-{m:02d}", "bookings": 70 + m * 4 + (12 if m in (6, 7, 12) else 0), "revenue": 22000 + m * 1500} for m in range(1, 7)]
    res = forecast_demand_and_revenue(series, horizon_months=4, target_key="bookings")
    assert len(res["model_comparison"]) == 3
    assert len(res["forecast"]) == 4
    assert res["forecast"][0]["upper_95"] >= res["forecast"][0]["predicted"] >= res["forecast"][0]["lower_95"]


def test_hybrid_recommender():
    catalog = [
        {"id": "1", "name": "Kyoto Shrines", "category": "cultural", "description": "Temples tea gardens heritage", "best_season": "spring", "price": 180, "rating": 4.8, "popularity_score": 92},
        {"id": "2", "name": "Bali Surf", "category": "adventure", "description": "Beaches waves surfing", "best_season": "summer", "price": 120, "rating": 4.5, "popularity_score": 88},
    ]
    recs = recommend_items(["cultural", "temples", "heritage"], "mid_range", catalog, top_k=2)
    assert recs[0]["name"] == "Kyoto Shrines"


def test_churn_clv_and_segmentation():
    customers = [
        {"id": f"c{i}", "full_name": f"Cust {i}", "total_bookings": 1 if i < 5 else 8, "total_spend": 400 if i < 5 else 9500, "cancellation_count": 3 if i < 5 else 0, "satisfaction_score": 2.4 if i < 5 else 4.9, "days_since_last_booking": 190 if i < 5 else 15}
        for i in range(10)
    ]
    out = predict_customer_churn_and_clv(customers)
    assert out[0]["risk_tier"] in {"high", "medium"}
    assert any(c["rfm_segment"] == "Champions" for c in out)


def test_fraud_anomaly_and_sentiment():
    bookings = [
        {"id": f"b{i}", "reference_code": f"TS-{i}", "total_amount": 500, "discount_amount": 20, "refunded_amount": 0}
        for i in range(8)
    ]
    bookings.append({"id": "bf", "reference_code": "TS-FRAUD", "total_amount": 15000, "discount_amount": 12000, "refunded_amount": 14500})
    alerts = detect_booking_fraud_anomalies(bookings)
    assert len(alerts) >= 1
    assert alerts[0]["reference_code"] == "TS-FRAUD"

    sent = analyze_reviews_sentiment([
        {"source": "hotel", "rating": 5, "comment": "Amazing clean spacious rooms and friendly staff"},
        {"source": "tour", "rating": 1, "comment": "Late pickup, dirty bus and terrible delay"},
    ])
    assert sent["positive"] == 1
    assert sent["negative"] == 1
    assert len(sent["top_complaints"]) >= 1
