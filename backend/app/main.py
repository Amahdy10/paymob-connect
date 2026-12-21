from fastapi import FastAPI

from app import models  # noqa: F401 - register SQLAlchemy models
from app.db import Base, engine
from app.routes import health, payments

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Paymob Connect API",
    version="0.2.0",
    description="A secure starter API for Paymob checkout integrations.",
)

app.include_router(health.router)
app.include_router(payments.router, prefix="/api/v1")
