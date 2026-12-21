from fastapi import FastAPI

from app.routes import health, payments

app = FastAPI(
    title="Paymob Connect API",
    version="0.1.0",
    description="A secure starter API for Paymob checkout integrations.",
)

app.include_router(health.router)
app.include_router(payments.router, prefix="/api/v1")
