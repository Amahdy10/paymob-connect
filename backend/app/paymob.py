import hashlib
import hmac
from typing import Any

# Paymob's documented transaction callback HMAC field order.
HMAC_FIELDS = (
    "amount_cents",
    "created_at",
    "currency",
    "error_occured",
    "has_parent_transaction",
    "id",
    "integration_id",
    "is_3d_secure",
    "is_auth",
    "is_capture",
    "is_refunded",
    "is_standalone_payment",
    "is_voided",
    "order.id",
    "owner",
    "pending",
    "source_data.pan",
    "source_data.sub_type",
    "source_data.type",
    "success",
)


def _nested_value(data: dict[str, Any], path: str) -> Any:
    value: Any = data
    for key in path.split("."):
        if not isinstance(value, dict):
            return None
        value = value.get(key)
    return value


def _stringify(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def calculate_transaction_hmac(transaction: dict[str, Any], secret: str) -> str:
    message = "".join(_stringify(_nested_value(transaction, field)) for field in HMAC_FIELDS)
    return hmac.new(secret.encode("utf-8"), message.encode("utf-8"), hashlib.sha512).hexdigest()


def verify_transaction_hmac(transaction: dict[str, Any], supplied_hmac: str, secret: str) -> bool:
    if not secret or not supplied_hmac:
        return False
    expected = calculate_transaction_hmac(transaction, secret)
    return hmac.compare_digest(expected, supplied_hmac.lower())
