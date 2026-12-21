from decimal import Decimal
from typing import Any

import httpx
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.config import get_settings

router = APIRouter(tags=["payments"])


class CheckoutRequest(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    description: str = Field(min_length=1, max_length=200)
    customer_first_name: str = Field(min_length=1, max_length=100)
    customer_last_name: str = Field(min_length=1, max_length=100)
    customer_email: str
    customer_phone: str = Field(min_length=5, max_length=30)


@router.post("/payments/checkout", status_code=status.HTTP_201_CREATED)
async def create_checkout(payload: CheckoutRequest) -> dict[str, Any]:
    """Create a Paymob intention. Callers must create their own order first.

    The API secret stays on this server. The returned client secret is intended
    for the hosted checkout flow; it is not a substitute for webhook verification.
    """
    settings = get_settings()
    if not settings.paymob_api_secret or not settings.paymob_public_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Paymob credentials are not configured. Add test credentials to .env.",
        )

    amount_minor = int(payload.amount * 100)
    currency = (payload.currency or settings.paymob_currency).upper()
    body = {
        "amount": amount_minor,
        "currency": currency,
        "payment_methods": [],
        "items": [
            {
                "name": payload.description,
                "amount": amount_minor,
                "description": payload.description,
                "quantity": 1,
            }
        ],
        "billing_data": {
            "first_name": payload.customer_first_name,
            "last_name": payload.customer_last_name,
            "email": payload.customer_email,
            "phone_number": payload.customer_phone,
            "street": "NA",
            "building": "NA",
            "floor": "NA",
            "apartment": "NA",
            "city": "Cairo",
            "state": "Cairo",
            "country": "EG",
            "postal_code": "00000",
        },
        "notification_url": f"{settings.app_base_url.rstrip('/')}/api/v1/payments/webhook",
        "redirection_url": f"{settings.app_base_url.rstrip('/')}/api/v1/payments/return",
    }

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.post(
                f"{settings.paymob_api_base_url.rstrip('/')}/v1/intention/",
                json={**body, "api_secret": settings.paymob_api_secret},
            )
            response.raise_for_status()
            intention = response.json()
    except httpx.HTTPStatusError as exc:
        # Do not leak Paymob response bodies or credentials to the client.
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Paymob rejected the checkout request. Check server logs and API configuration.",
        ) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not reach Paymob. Try again later.",
        ) from exc

    client_secret = intention.get("client_secret")
    if not client_secret:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Paymob response did not include a checkout client secret.",
        )

    checkout_url = (
        "https://accept.paymob.com/unifiedcheckout/"
        f"?publicKey={settings.paymob_public_key}&clientSecret={client_secret}"
    )
    return {
        "intention_id": intention.get("id"),
        "client_secret": client_secret,
        "checkout_url": checkout_url,
        "currency": currency,
        "amount": str(payload.amount),
        "status": "pending",
    }


@router.post("/payments/webhook", include_in_schema=False)
async def payment_webhook() -> dict[str, str]:
    """Placeholder only: never treat an unverified notification as paid."""
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Webhook verification is not configured yet; no payment will be marked as paid.",
    )


@router.get("/payments/return", include_in_schema=False)
async def payment_return() -> dict[str, str]:
    return {
        "status": "pending_verification",
        "message": "Return redirects are not proof of payment. Wait for a verified Paymob notification.",
    }
