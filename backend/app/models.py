from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer, JSON, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Payment(Base):
    __tablename__ = "payments"
    __table_args__ = (UniqueConstraint("merchant_reference", name="uq_payment_merchant_reference"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    merchant_reference: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    intention_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    paymob_order_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    transaction_id: Mapped[str | None] = mapped_column(String(128), nullable=True, unique=True, index=True)
    amount_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="creating", index=True)
    customer_email: Mapped[str] = mapped_column(String(320), nullable=False)
    callback_payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)
