# Paymob Connect

A secure starter for integrating Paymob payments into a website, with a path to ChatGPT tools.

> **Status:** early scaffold. A GitHub Actions test workflow is configured; the first run is still pending. Use Paymob test credentials until the full checkout and callback flow has been tested end to end.

## Architecture

- **API:** FastAPI; Paymob secret credentials remain server-side.
- **Checkout:** creates a local pending payment, then a Paymob payment intention and hosted checkout URL.
- **Persistence:** SQLAlchemy stores payment references, amount, currency, status, transaction ID, and a sanitized callback record. SQLite is the local default; set `DATABASE_URL` to PostgreSQL in deployment.
- **Webhooks:** validates Paymob's transaction callback HMAC-SHA512 before correlating the transaction and updating payment status.
- **ChatGPT:** evaluate Paymob's official MCP/AI integration before building a duplicate custom adapter.

## Local setup

1. Copy `.env.example` to `.env`.
2. Set a long random `CHECKOUT_API_KEY`.
3. Add Paymob **test** API secret, public key, HMAC secret, and integration ID.
4. Run:

   ```bash
   cd backend
   python -m venv .venv
   # Windows: .venv\\Scripts\\activate
   # macOS/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   uvicorn app.main:app --reload
   ```

5. Open `http://localhost:8000/docs`.

## Environment

See `.env.example`. Important values:

- `CHECKOUT_API_KEY`: protects the server-to-server checkout endpoint via `X-Checkout-Key`. Never expose it in browser JavaScript.
- `PAYMOB_API_SECRET`: sent as an Authorization Token from the backend only.
- `PAYMOB_PUBLIC_KEY`: used to construct the hosted checkout URL.
- `PAYMOB_HMAC_SECRET`: used only to verify callback signatures.
- `PAYMOB_INTEGRATION_ID`: test integration ID matching the test API key.
- `DATABASE_URL`: defaults to local SQLite; use PostgreSQL for deployment.
- `APP_BASE_URL`: must be publicly reachable by Paymob for webhook delivery.

## Automated checks

GitHub Actions runs the backend pytest suite on pushes and pull requests targeting `main`. The current automated suite covers transaction HMAC verification and tamper rejection; it does not replace a real Paymob sandbox checkout and webhook test.

## Current API

- `GET /health` — health check.
- `POST /api/v1/payments/checkout` — server-to-server checkout creation; requires `X-Checkout-Key`.
- Paymob posts transaction notifications to `POST /api/v1/payments/webhook?hmac=...`.

The checkout endpoint is still a starter: before a real storefront uses it, calculate price and product details from a trusted server-side order/catalogue rather than accepting the amount from an untrusted browser.

## Payment safety

- Never commit `.env`, API secrets, HMAC secrets, passwords, or production customer data.
- Do not trust a browser redirect as proof of payment.
- Only a callback with a valid HMAC, matching local payment reference/order, amount, and currency can update payment status.
- Duplicate deliveries for the same transaction are idempotent; card-related fields are not persisted in the callback audit record.
- Before production, add database migrations, order ownership/authentication, rate limits, structured audit logs, monitoring, and reconciliation.

## Official references

- [Paymob transaction callbacks](https://developers.paymob.com/paymob-docs/developers/webhook-callbacks-and-hmac/transaction-callbacks)
- [Paymob HMAC](https://developers.paymob.com/paymob-docs/developers/webhook-callbacks-and-hmac/hmac)
- [Create Intention API](https://developers.paymob.com/paymob-docs/developers/intention-apis/create-intention)

## Roadmap

- [x] FastAPI scaffold
- [x] Local payment persistence
- [x] Transaction callback HMAC verification
- [x] Callback amount/currency matching and duplicate delivery handling
- [ ] Automated end-to-end sandbox callback test
- [ ] Website checkout example
- [ ] ChatGPT integration using Paymob's official MCP capability where suitable
- [ ] PostgreSQL migrations, deployment, monitoring, production-readiness review
