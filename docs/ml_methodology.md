# AI & Machine Learning Methodology

TravelSphere's AI/ML Intelligence suite (`backend/app/services/ml_engine.py`) uses **NumPy, Pandas, and Scikit-learn** directly on live database records.

| Capability | Algorithm / Method | Output & Safeguards |
|---|---|---|
| **Demand Forecasting** | Compares 3-month Moving Average, Seasonal Naive, and Ridge Trend + Fourier Seasonality | MAE, RMSE, MAPE comparison; selects lowest-RMSE model; forward 95% confidence intervals |
| **Revenue Forecasting** | Ridge regression with sin/cos annual harmonics | Forward monthly revenue projection with widening 95% residual intervals |
| **Hybrid Recommendations** | TF-IDF cosine similarity + budget fit + popularity + rating blend | Ranked destination/tour recommendations with human-readable match reasons |
| **Dynamic Pricing** | Occupancy, lead-time, and seasonal multiplier model | **Advisory only** — never modifies live rates without manager approval |
| **Churn & CLV** | RandomForest classifier (sigmoid fallback for cohorts < 8) + KMeans RFM clustering | Churn probability, risk tier, CLV estimate, explainable drivers & retention action |
| **Fraud Detection** | Hybrid deterministic rules + `IsolationForest` anomaly scoring | Flags high-discount, high-refund, extreme-value, and statistical outlier bookings |
| **Sentiment Analysis** | Rating-aware lexicon scoring + negative keyword aggregation | Positive/neutral/negative distribution & top complaint terms |
| **Destination Intelligence** | Composite growth score combining popularity & rating | Hotspot / Growing / Emerging tier classification |
