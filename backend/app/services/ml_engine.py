"""TravelSphere AI/ML Intelligence Engines powered by NumPy, Pandas, and Scikit-learn."""
import math
import re
from collections import Counter
from typing import Any
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import StandardScaler


def _safe_mape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    mask = y_true != 0
    if not np.any(mask):
        return 0.0
    return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100.0)


def forecast_demand_and_revenue(
    monthly_series: list[dict[str, Any]],
    horizon_months: int = 6,
    target_key: str = "bookings",
) -> dict[str, Any]:
    """Compare Moving Average, Seasonal Naive, and Ridge Trend+Seasonality models.

    Selects the best model by RMSE on a holdout tail and produces forward forecasts with 95% CI.
    """
    if len(monthly_series) < 6:
        # Synthesize minimal historical baseline ONLY as clearly labeled fallback when live history < 6 months
        base_vals = [m.get(target_key, 0.0) for m in monthly_series] or [40.0]
        avg_val = max(10.0, float(np.mean(base_vals)))
        synthetic_note = True
        series = [
            round(avg_val * (1.0 + 0.18 * math.sin(2 * math.pi * i / 12) + 0.02 * i), 2)
            for i in range(18)
        ]
        labels = [f"H-{18 - i}" for i in range(18)]
    else:
        synthetic_note = False
        series = [float(m.get(target_key, 0.0)) for m in monthly_series]
        labels = [str(m.get("month", f"M{i+1}")) for i, m in enumerate(monthly_series)]

    y = np.array(series, dtype=float)
    n = len(y)
    split = max(4, n - min(4, n // 3))

    def _build_features(indices: np.ndarray) -> np.ndarray:
        return np.column_stack([
            indices,
            np.sin(2 * np.pi * indices / 12.0),
            np.cos(2 * np.pi * indices / 12.0),
        ])

    # 1. Moving Average (window=3)
    ma_preds = np.array([np.mean(y[max(0, i - 3):i]) for i in range(split, n)])
    # 2. Seasonal Naive (lag=12 fallback lag=1)
    sn_preds = np.array([y[i - 12] if i >= 12 else y[i - 1] for i in range(split, n)])
    # 3. Ridge Trend + Fourier Seasonality
    idx_all = np.arange(n, dtype=float)
    X_train = _build_features(idx_all[:split])
    X_test = _build_features(idx_all[split:])
    ridge = Ridge(alpha=1.0).fit(X_train, y[:split])
    ridge_preds = np.maximum(0.0, ridge.predict(X_test))

    y_test = y[split:]
    comparison = []
    for name, preds in [("moving_average_3m", ma_preds), ("seasonal_naive", sn_preds), ("ridge_seasonal_trend", ridge_preds)]:
        comparison.append({
            "model": name,
            "mae": round(float(mean_absolute_error(y_test, preds)), 2),
            "rmse": round(float(math.sqrt(mean_squared_error(y_test, preds))), 2),
            "mape_pct": round(_safe_mape(y_test, preds), 2),
        })
    best = min(comparison, key=lambda c: c["rmse"])

    # Refit Ridge on full history for smooth forward projection + residual std CI
    ridge_full = Ridge(alpha=1.0).fit(_build_features(idx_all), y)
    fitted = ridge_full.predict(_build_features(idx_all))
    resid_std = float(np.std(y - fitted)) if n > 3 else float(np.std(y) * 0.15)
    future_idx = np.arange(n, n + horizon_months, dtype=float)
    future_vals = np.maximum(0.0, ridge_full.predict(_build_features(future_idx)))

    forecasts = []
    for step, val in enumerate(future_vals, start=1):
        ci = 1.96 * resid_std * math.sqrt(1.0 + step * 0.08)
        forecasts.append({
            "step": step,
            "period": f"F+{step}",
            "predicted": round(float(val), 2),
            "lower_95": round(max(0.0, float(val - ci)), 2),
            "upper_95": round(float(val + ci), 2),
        })

    return {
        "target": target_key,
        "selected_model": best["model"],
        "model_comparison": comparison,
        "used_baseline_history": synthetic_note,
        "history": [{"period": lbl, "actual": round(float(v), 2)} for lbl, v in zip(labels, y)],
        "forecast": forecasts,
    }


def recommend_items(
    query_preferences: list[str],
    budget_tier: str,
    catalog: list[dict[str, Any]],
    top_k: int = 6,
) -> list[dict[str, Any]]:
    """Content-based TF-IDF cosine similarity recommender blended with popularity & budget match."""
    if not catalog:
        return []
    budget_map = {"budget": 100.0, "mid_range": 250.0, "luxury": 900.0}
    target_budget = budget_map.get(budget_tier, 250.0)
    query_text = " ".join(query_preferences) or "cultural beach city leisure"
    docs = [query_text] + [
        f"{c.get('name', '')} {c.get('category', '')} {c.get('description', '')} {c.get('best_season', '')}"
        for c in catalog
    ]
    vec = TfidfVectorizer(stop_words="english")
    matrix = vec.fit_transform(docs)
    sims = cosine_similarity(matrix[0:1], matrix[1:]).flatten()

    scored = []
    for idx, item in enumerate(catalog):
        price = float(item.get("price", target_budget))
        budget_fit = max(0.0, 1.0 - abs(price - target_budget) / max(target_budget, price, 1.0))
        pop_norm = min(1.0, float(item.get("popularity_score", 70.0)) / 100.0)
        rating_norm = min(1.0, float(item.get("rating", 4.2)) / 5.0)
        score = 0.45 * float(sims[idx]) + 0.25 * budget_fit + 0.15 * pop_norm + 0.15 * rating_norm
        scored.append({
            **item,
            "recommendation_score": round(score * 100.0, 1),
            "reason": f"Matches preferences ({round(float(sims[idx]) * 100)}% text fit) & {budget_tier} budget",
        })
    scored.sort(key=lambda x: x["recommendation_score"], reverse=True)
    return scored[:top_k]


def predict_customer_churn_and_clv(customers: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Estimate churn risk, explainable drivers, retention actions, and CLV."""
    if not customers:
        return []
    df = pd.DataFrame(customers)
    for col, default in [
        ("total_bookings", 1),
        ("total_spend", 500.0),
        ("cancellation_count", 0),
        ("satisfaction_score", 4.0),
        ("days_since_last_booking", 60),
    ]:
        if col not in df.columns:
            df[col] = default
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(default)

    # Heuristic risk label to calibrate RandomForest probability when historical churn flags aren't stored
    raw_risk = (
        0.004 * df["days_since_last_booking"]
        + 0.18 * df["cancellation_count"]
        - 0.22 * (df["satisfaction_score"] - 3.0)
        - 0.06 * df["total_bookings"]
    )
    y_label = (raw_risk > 0.35).astype(int)
    features = df[["total_bookings", "total_spend", "cancellation_count", "satisfaction_score", "days_since_last_booking"]]

    if len(df) >= 8 and y_label.nunique() == 2:
        clf = RandomForestClassifier(n_estimators=60, max_depth=4, random_state=42)
        clf.fit(features, y_label)
        probs = clf.predict_proba(features)[:, 1]
    else:
        # Smooth sigmoid probability fallback for very small cohorts
        probs = 1.0 / (1.0 + np.exp(-raw_risk * 2.2))

    # KMeans segmentation into 3 tiers when enough customers exist
    if len(df) >= 3:
        scaler = StandardScaler()
        scaled = scaler.fit_transform(df[["total_bookings", "total_spend", "days_since_last_booking"]])
        k = min(3, len(df))
        clusters = KMeans(n_clusters=k, n_init=10, random_state=42).fit_predict(scaled)
        spend_rank = df.groupby(clusters)["total_spend"].mean().sort_values(ascending=False).index.tolist()
        cluster_names = {c: lbl for c, lbl in zip(spend_rank, ["Champions", "Regulars", "At-Risk/Occasional"])}
        rfm_labels = [cluster_names[c] for c in clusters]
    else:
        rfm_labels = ["Champions" if s >= 2000 else "Regulars" for s in df["total_spend"]]

    results = []
    for idx, row in df.iterrows():
        prob = float(probs[idx])
        risk_tier = "high" if prob >= 0.65 else ("medium" if prob >= 0.35 else "low")
        drivers = []
        if row["days_since_last_booking"] > 120:
            drivers.append(f"Inactive for {int(row['days_since_last_booking'])} days")
        if row["cancellation_count"] >= 2:
            drivers.append(f"{int(row['cancellation_count'])} prior cancellations")
        if row["satisfaction_score"] < 3.5:
            drivers.append(f"Low satisfaction ({row['satisfaction_score']}/5)")
        if not drivers:
            drivers.append("Healthy booking cadence & satisfaction")

        action = (
            "Send personalized win-back voucher & agent check-in"
            if risk_tier == "high"
            else ("Offer loyalty bonus points on next trip" if risk_tier == "medium" else "Invite to VIP seasonal previews")
        )
        avg_order = row["total_spend"] / max(1.0, row["total_bookings"])
        expected_future_bookings = max(0.2, (1.0 - prob) * max(1.2, row["total_bookings"] * 0.6))
        clv = round(row["total_spend"] + avg_order * expected_future_bookings, 2)

        results.append({
            "customer_id": row.get("id", str(idx)),
            "full_name": row.get("full_name", "Customer"),
            "churn_probability": round(prob, 3),
            "risk_tier": risk_tier,
            "rfm_segment": rfm_labels[idx],
            "predicted_clv": clv,
            "repeat_booking_probability": round(max(0.05, 1.0 - prob * 0.85), 3),
            "key_drivers": drivers,
            "recommended_action": action,
        })
    results.sort(key=lambda r: r["churn_probability"], reverse=True)
    return results


def detect_booking_fraud_anomalies(bookings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Hybrid deterministic rules + IsolationForest anomaly detection."""
    if not bookings:
        return []
    df = pd.DataFrame(bookings)
    for col in ("total_amount", "discount_amount", "refunded_amount", "cancellation_fee"):
        if col not in df.columns:
            df[col] = 0.0
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
    df["discount_ratio"] = np.where(df["total_amount"] > 0, df["discount_amount"] / (df["total_amount"] + df["discount_amount"]), 0.0)
    df["refund_ratio"] = np.where(df["total_amount"] > 0, df["refunded_amount"] / df["total_amount"], 0.0)

    X = df[["total_amount", "discount_ratio", "refund_ratio"]].values
    if len(df) >= 5:
        iso = IsolationForest(contamination=min(0.2, max(0.05, 1.0 / len(df))), random_state=42)
        preds = iso.fit_predict(X)
        scores = -iso.decision_function(X)
    else:
        preds = np.ones(len(df))
        scores = np.zeros(len(df))

    alerts = []
    for idx, row in df.iterrows():
        reasons = []
        if row["discount_ratio"] > 0.40:
            reasons.append(f"Abnormal discount ratio ({round(row['discount_ratio'] * 100)}%)")
        if row["refund_ratio"] > 0.85 and row["total_amount"] > 500:
            reasons.append(f"High-value near-full refund ({round(row['refund_ratio'] * 100)}%)")
        if row["total_amount"] > 10000:
            reasons.append(f"Very high booking value (${row['total_amount']:,.2f})")
        if preds[idx] == -1:
            reasons.append("IsolationForest statistical outlier")
        if reasons:
            severity = "high" if len(reasons) >= 2 else "medium"
            alerts.append({
                "booking_id": row.get("id", str(idx)),
                "reference_code": row.get("reference_code", ""),
                "total_amount": round(float(row["total_amount"]), 2),
                "anomaly_score": round(float(scores[idx]), 3),
                "severity": severity,
                "reasons": reasons,
                "status": "open",
            })
    alerts.sort(key=lambda a: (a["severity"] == "high", a["anomaly_score"]), reverse=True)
    return alerts


_POS_WORDS = {
    "amazing", "great", "excellent", "clean", "friendly", "unforgettable", "wonderful",
    "smooth", "comfortable", "spacious", "helpful", "fantastic", "perfect", "beautiful", "loved", "best",
}
_NEG_WORDS = {
    "late", "dirty", "rude", "delay", "delayed", "expensive", "noisy", "poor", "bad",
    "terrible", "cancelled", "broken", "cold", "slow", "refund", "overpriced", "worst", "disappointed",
}


def analyze_reviews_sentiment(reviews: list[dict[str, Any]]) -> dict[str, Any]:
    """Lexicon + rating-aware sentiment analysis with common complaint keyword extraction."""
    if not reviews:
        return {"total_reviews": 0, "positive": 0, "neutral": 0, "negative": 0, "avg_sentiment_score": 0.0, "top_complaints": [], "items": []}
    counts = {"positive": 0, "neutral": 0, "negative": 0}
    complaint_tokens: Counter[str] = Counter()
    items = []
    score_sum = 0.0

    for rev in reviews:
        text = str(rev.get("comment", ""))
        tokens = re.findall(r"[a-z]+", text.lower())
        pos = sum(1 for t in tokens if t in _POS_WORDS)
        neg = sum(1 for t in tokens if t in _NEG_WORDS)
        rating = float(rev.get("rating", 3))
        raw_score = (pos - neg) * 0.25 + (rating - 3.0) * 0.35
        score = max(-1.0, min(1.0, raw_score))
        if score >= 0.2:
            label = "positive"
        elif score <= -0.2:
            label = "negative"
        else:
            label = "neutral"
        counts[label] += 1
        score_sum += score
        if label == "negative":
            for t in tokens:
                if t in _NEG_WORDS:
                    complaint_tokens[t] += 1
        items.append({
            "source": rev.get("source", "review"),
            "rating": rating,
            "comment": text[:160],
            "sentiment": label,
            "score": round(score, 3),
        })

    return {
        "total_reviews": len(reviews),
        **counts,
        "avg_sentiment_score": round(score_sum / len(reviews), 3),
        "top_complaints": [{"keyword": k, "mentions": v} for k, v in complaint_tokens.most_common(6)],
        "items": items[:50],
    }
