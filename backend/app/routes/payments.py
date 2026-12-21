from decimal import Decimal
from typing import Any
from uuid import uuid4
import hmac

import httpx
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.models import Payment
from app.paymob import verify_transaction_hmac

router = APIRouter(tags=["payments"])


class CheckoutRequest(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    description: str = Field(min_length=1, max_length=200)
    customer_first_name: str = Field(min_length=1, max_length=100)
    customer_last_name: str = Field(min_length=1, max_length=100)
    customer_email: str = Field(min_length=3, max_length=320)
    customer_phone: str = Field(min_length=5, max_length=30)


@router.post("/payments/checkout", status_code=status.HTTP_201_CREATED)
async def create_checkout(
    payload: CheckoutRequest,
    x_checkout_key: str | None = Header(default=None, alias="X-Checkout-Key"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Create a local pending record, then request a Paymob hosted checkout.

    This is a server-to-server endpoint. The checkout key must never be placed
    in browser JavaScript. Production apps should derive amount/description from
    a trusted server-side product/order record, not accept client-supplied prices.
    """
    settings = get_settings()
    if not settings.checkout_api_key or not hmac.compare_digest(x_checkout_key or "", settings.checkout_api_key):
        raise HTTPException(status_code=401, detail="Unauthorized checkout request.")
    if not settings.paymob_api_secret or not settings.paymob_public_key or not settings.paymob_integration_id:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Configure Paymob test API secret, public key, and integration ID in .env.",
        )

    amount_cents = int(payload.amount * 100)
    currency = (payload.currency or settings.paymob_currency).upper()
    merchant_reference = str(uuid4())
    payment = Payment(
        merchant_reference=merchant_reference,
        amount_cents=amount_cents,
        currency=currency,
        status="creating",
        customer_email=payload.customer_email,
    )
    db.add(payment)
    db.commit()
    db.refresh(payment)

    body = {
        "amount": amount_cents,
        "currency": currency,
        "payment_methods": [settings.paymob_integration_id],
        "items": [{
            "name": payload.description,
            "amount": amount_cents,
            "description": payload.description,
            "quantity": 1,
        }],
        "billing_data": {
            "first_name": payload.customer_first_name,
            "last_name": payload.customer_last_name,
            "email": payload.customer_email,
            "phone_number": payload.customer_phone,
            "street": "NA", "building": "NA", "floor": "NA", "apartment": "NA",
            "city": "Cairo", "state": "Cairo", "country": "EG", "postal_code": "00000",
        },
        "special_reference": merchant_reference,
        "notification_url": f"{settings.app_base_url.rstrip('/')}/api/v1/payments/webhook",
        "redirection_url": f"{settings.app_base_url.rstrip('/')}/api/v1/payments/return",
    }

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.post(
                f"{settings.paymob_api_base_url.rstrip('/')}/v1/intention/",
                json=body,
                headers={"Authorization": f"Token {settings.paymob_api_secret}"},
            )
            response.raise_for_status()
            intention = response.json()
    except httpx.HTTPError as exc:
        payment.status = "creation_failed"
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Paymob checkout creation failed. Check server configuration and logs.",
        ) from exc

    client_secret = intention.get("client_secret")
    if not client_secret:
        payment.status = "creation_failed"
        db.commit()
        raise HTTPException(status_code=502, detail="Paymob did not return a checkout client secret.")

    payment.intention_id = str(intention.get("id") or "") or None
    payment.paymob_order_id = str(intention.get("intention_order_id") or "") or None
    payment.status = "pending"
    db.commit()

    return {
        "payment_id": payment.id,
        "merchant_reference": merchant_reference,
        "intention_id": payment.intention_id,
        "client_secret": client_secret,
        "checkout_url": (
            "https://accept.paymob.com/unifiedcheckout/"
            f"?publicKey={settings.paymob_public_key}&clientSecret={client_secret}"
        ),
        "currency": currency,
        "amount": str(payload.amount),
        "status": payment.status,
    }


@router.post("/payments/webhook", include_in_schema=False)
async def payment_webhook(
    request: Request,
    hmac_value: str | None = Query(default=None, alias="hmac"),
    db: Session = Depends(get_db),
) -> dict[str, bool]:
    settings = get_settings()
    if not settings.paymob_hmac_secret:
        raise HTTPException(status_code=503, detail="Paymob HMAC secret is not configured.")

    try:
        payload = await request.json()
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Invalid JSON callback.") from exc

    transaction = payload.get("obj") if isinstance(payload, dict) else None
    if not isinstance(transaction, dict):
        raise HTTPException(status_code=400, detail="Expected Paymob transaction callback object.")
    if not verify_transaction_hmac(transaction, hmac_value or "", settings.paymob_hmac_secret):
        raise HTTPException(status_code=403, detail="Invalid Paymob callback signature.")

    transaction_id = transaction.get("id")
    order = transaction.get("order") or {}
    paymob_order_id = order.get("id") if isinstance(order, dict) else order
    merchant_reference = order.get("merchant_order_id") if isinstance(order, dict) else None
    merchant_reference = merchant_reference or transaction.get("merchant_order_id")

    payment = None
    if merchant_reference:
        payment = db.query(Payment).filter(Payment.merchant_reference == str(merchant_reference)).first()
    if payment is None and paymob_order_id is not None:
        payment = db.query(Payment).filter(Payment.paymob_order_id == str(paymob_order_id)).first()
    if payment is None:
        raise HTTPException(status_code=404, detail="No local payment matches this Paymob callback.")

    if transaction_id is None:
        raise HTTPException(status_code=400, detail="Callback is missing transaction ID.")
    if payment.transaction_id not in (None, str(transaction_id)):
        raise HTTPException(status_code=409, detail="Payment is already associated with another transaction.")

    callback_amount = transaction.get("amount_cents")
    callback_currency = transaction.get("currency")
    if callback_amount is None or int(callback_amount) != payment.amount_cents:
        raise HTTPException(status_code=409, detail="Callback amount is missing or does not match local payment.")
    if not callback_currency or str(callback_currency).upper() != payment.currency.upper():
        raise HTTPException(status_code=409, detail="Callback currency is missing or does not match local payment.")

    payment.transaction_id = str(transaction_id)
    # Store only non-sensitive fields needed for audit/debugging; do not persist card data.
    payment.callback_payload = {
        key: transaction.get(key)
        for key in ("id", "success", "pending", "amount_cents", "currency", "created_at",
                    "integration_id", "error_occured", "is_refunded", "is_voided")
    }
    payment.callback_payload["order_id"] = str(paymob_order_id) if paymob_order_id is not None else None

    if transaction.get("is_refunded") is True:
        payment.status = "refunded"
    elif transaction.get("is_voided") is True:
        payment.status = "voided"
    elif (transaction.get("success") is True and transaction.get("pending") is False
            and not transaction.get("error_occured")):
        payment.status = "paid"
    elif transaction.get("success") is False and transaction.get("pending") is False:
        payment.status = "failed"
    else:
        payment.status = "pending"
    db.commit()
    return {"received": True}


@router.get("/payments/return", include_in_schema=False)
async def payment_return() -> dict[str, str]:
    return {
        "status": "pending_verification",
        "message": "This redirect is for display only. Payment status is confirmed by a verified Paymob webhook.",
    }
