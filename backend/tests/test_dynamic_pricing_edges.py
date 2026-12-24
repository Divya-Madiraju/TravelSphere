from datetime import date, timedelta
import pytest
from app.services.hotel_analytics_service import calculate_dynamic_quote


def test_dynamic_quote_high_low_and_mid_occupancy():
    high = calculate_dynamic_quote(200.0, occupancy_pct=92.0, days_to_checkin=2, seasonal_multiplier=1.2)
    assert high["occupancy_factor"] == 1.25
    assert high["lead_time_factor"] == 1.08
    assert high["recommended_nightly_rate"] == 324.0

    low = calculate_dynamic_quote(200.0, occupancy_pct=20.0, days_to_checkin=60, seasonal_multiplier=1.0)
    assert low["occupancy_factor"] == 0.9
    assert low["lead_time_factor"] == 0.95
    assert low["recommended_nightly_rate"] == 171.0

    mid = calculate_dynamic_quote(150.0, occupancy_pct=55.0, days_to_checkin=14, seasonal_multiplier=1.0)
    assert mid["delta_percent"] == 0.0
