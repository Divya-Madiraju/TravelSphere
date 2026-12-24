from app.services.adapters import (
    ConsoleEmailAdapter,
    SandboxMapAdapter,
    SandboxPaymentAdapter,
    SandboxWeatherAdapter,
)


def test_sandbox_payment_adapter():
    gw = SandboxPaymentAdapter()
    ok = gw.charge(250.0, "USD", "TS-1", "tok_sandbox_ok")
    assert ok["status"] == "succeeded"
    assert ok["is_sandbox"] is True
    fail = gw.charge(250.0, "USD", "TS-2", "tok_fail_declined")
    assert fail["status"] == "failed"
    rf = gw.refund(ok["transaction_ref"], 100.0, "Partial refund")
    assert rf["status"] == "refunded"


def test_email_weather_and_map_adapters():
    mail = ConsoleEmailAdapter()
    res = mail.send("traveller@example.com", "Confirmed", "Your trip is booked.")
    assert res["status"] == "queued"
    assert len(mail.sent_messages) == 1

    wx = SandboxWeatherAdapter().get_forecast_summary("Tokyo")
    assert wx["is_sandbox"] is True
    assert "temperature_c" in wx

    geo = SandboxMapAdapter().geocode("Paris, France")
    assert round(geo["latitude"], 2) == 48.86
