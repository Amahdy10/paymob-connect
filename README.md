# Paymob Connect

A secure starter for integrating Paymob payments into a website, with a path to ChatGPT tools.

> **Status:** early scaffold. No live payments are enabled. Use Paymob test credentials until the integration and webhook verification have been tested end to end.

## Architecture

- **API:** FastAPI service; keeps Paymob secret credentials on the server.
- **Checkout:** creates Paymob payment intentions and returns the hosted-checkout client secret to the calling website.
- **Webhooks:** payment status must be confirmed server-side using Paymob's documented signature/HMAC procedure before an order is marked paid.
- **ChatGPT:** evaluate Paymob's official MCP/AI integration first. A custom MCP adapter should only be added if the official integration does not expose the required operations.
- **Storage:** PostgreSQL will hold orders and payment records in the next implementation phase.

## Current setup

1. Copy `.env.example` to `.env`.
2. Add your Paymob **test** API secret and public key.
3. Run the API:

   ```bash
   cd backend
   python -m venv .venv
   # Windows: .venv\\Scripts\\activate
   # macOS/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   uvicorn app.main:app --reload
   ```

4. Open `http://localhost:8000/docs`.

## Configuration

| Variable | Purpose |
| --- | --- |
| `PAYMOB_API_BASE_URL` | Regional API base URL; Egypt defaults to `https://accept.paymob.com`. |
| `PAYMOB_API_SECRET` | Server-side API secret. Never expose it to a browser or commit it. |
| `PAYMOB_PUBLIC_KEY` | Public key used to construct hosted checkout URL. |
| `PAYMOB_CURRENCY` | Defaults to `EGP`. |
| `APP_BASE_URL` | Public base URL of this API, used for callbacks. |

## Safety

- Never commit real API keys, HMAC secrets, passwords, or production customer data.
- Do not trust a browser redirect as proof of payment.
- Do not fulfill an order until a verified Paymob server notification confirms the transaction.
- Refunds and other money-moving operations must require explicit authorization and idempotency.
- Keep the integration in test mode until webhook verification and reconciliation tests pass.

## Official references

- [Paymob Developer Portal](https://developers.paymob.com/)
- [API integration path](https://developers.paymob.com/paymob-docs/integration-paths/apis)
- [Create Intention API](https://developers.paymob.com/paymob-docs/developers/intention-apis/create-intention)

## Roadmap

- [x] Initial FastAPI project scaffold
- [ ] Paymob test-mode intention creation
- [ ] Verified webhook handling and idempotent payment persistence
- [ ] Website checkout example
- [ ] ChatGPT integration using Paymob's official MCP capability where suitable
- [ ] Automated tests, deployment, monitoring, and production-readiness review
