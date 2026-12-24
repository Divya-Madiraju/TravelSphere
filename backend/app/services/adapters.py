"""Replaceable external provider adapters with zero-cost sandbox defaults."""
import abc
import hashlib
import secrets
from typing import Any


class PaymentAdapter(abc.ABC):
    provider_name: str
    is_sandbox: bool

    @abc.abstractmethod
    def charge(self, amount: float, currency: str, reference: str, payment_token: str) -> dict[str, Any]: ...

    @abc.abstractmethod
    def refund(self, transaction_ref: str, amount: float, reason: str = "") -> dict[str, Any]: ...


class SandboxPaymentAdapter(PaymentAdapter):
    """Tokenized sandbox payment gateway. Never receives or stores raw card numbers or CVVs."""

    provider_name = "sandbox"
    is_sandbox = True

    def charge(self, amount: float, currency: str, reference: str, payment_token: str) -> dict[str, Any]:
        if amount <= 0:
            return {"status": "failed", "reason": "Amount must be positive", "is_sandbox": True}
        if payment_token.startswith("tok_fail"):
            return {"status": "failed", "reason": "Simulated sandbox decline", "is_sandbox": True}
        tx_ref = f"SBX-TX-{secrets.token_hex(6).upper()}"
        return {
            "status": "succeeded",
            "transaction_ref": tx_ref,
            "amount": round(amount, 2),
            "currency": currency,
            "reference": reference,
            "provider": self.provider_name,
            "is_sandbox": True,
        }

    def refund(self, transaction_ref: str, amount: float, reason: str = "") -> dict[str, Any]:
        return {
            "status": "refunded",
            "refund_ref": f"SBX-RF-{secrets.token_hex(6).upper()}",
            "original_transaction_ref": transaction_ref,
            "amount": round(amount, 2),
            "reason": reason,
            "provider": self.provider_name,
            "is_sandbox": True,
        }


class EmailAdapter(abc.ABC):
    provider_name: str

    @abc.abstractmethod
    def send(self, recipient: str, subject: str, body: str) -> dict[str, Any]: ...


class ConsoleEmailAdapter(EmailAdapter):
    provider_name = "console"

    def __init__(self) -> None:
        self.sent_messages: list[dict[str, str]] = []

    def send(self, recipient: str, subject: str, body: str) -> dict[str, Any]:
        record = {"recipient": recipient, "subject": subject, "body": body, "message_id": f"msg-{secrets.token_hex(5)}"}
        self.sent_messages.append(record)
        return {"status": "queued", "provider": self.provider_name, "message_id": record["message_id"], "is_sandbox": True}


class WeatherAdapter(abc.ABC):
    @abc.abstractmethod
    def get_forecast_summary(self, city: str) -> dict[str, Any]: ...


class SandboxWeatherAdapter(WeatherAdapter):
    def get_forecast_summary(self, city: str) -> dict[str, Any]:
        h = int(hashlib.md5(city.lower().encode()).hexdigest()[:6], 16)
        temp_c = 14 + (h % 20)
        conditions = ["Sunny", "Partly Cloudy", "Clear Breeze", "Mild Showers"][h % 4]
        return {
            "city": city,
            "temperature_c": temp_c,
            "condition": conditions,
            "advisory": "Simulated sandbox weather outlook; verify live forecast before travel.",
            "is_sandbox": True,
        }


class MapAdapter(abc.ABC):
    @abc.abstractmethod
    def geocode(self, place: str) -> dict[str, Any]: ...


class SandboxMapAdapter(MapAdapter):
    _KNOWN = {
        "paris": (48.8566, 2.3522),
        "tokyo": (35.6762, 139.6503),
        "kyoto": (35.0116, 135.7681),
        "dubai": (25.2048, 55.2708),
        "singapore": (1.3521, 103.8198),
        "london": (51.5072, -0.1276),
        "lisbon": (38.7223, -9.1393),
        "new york": (40.7128, -74.0060),
        "mumbai": (19.0760, 72.8777),
        "bali": (-8.3405, 115.0920),
    }

    def geocode(self, place: str) -> dict[str, Any]:
        key = place.strip().lower()
        for name, coords in self._KNOWN.items():
            if name in key:
                return {"place": place, "latitude": coords[0], "longitude": coords[1], "is_sandbox": True}
        return {"place": place, "latitude": 20.0, "longitude": 0.0, "is_sandbox": True}


payment_adapter: PaymentAdapter = SandboxPaymentAdapter()
email_adapter: EmailAdapter = ConsoleEmailAdapter()
weather_adapter: WeatherAdapter = SandboxWeatherAdapter()
map_adapter: MapAdapter = SandboxMapAdapter()
