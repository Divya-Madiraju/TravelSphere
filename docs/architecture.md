# TravelSphere Architecture

## High-Level System Architecture

TravelSphere follows a layered modular monolith architecture that cleanly separates API transport, domain services, replaceable provider adapters, AI/ML pipelines, and persistence:

```text
React + TypeScript SPA (Traveller Portal & Enterprise Admin Console)
        │  REST / JSON (JWT + Tenant Scope)
        ▼
FastAPI Gateway (/api/v1)
  ├── Middleware: CORS, Security Headers, Rate Limiter, Structured Logging
  ├── Dependencies: Auth, RBAC, Tenant Isolation, DB Session
  ├── Domain Routers (20+ cohesive REST modules)
  ├── Business Services & Transactional Booking Engine
  ├── Replaceable Provider Adapters (Payment, Email, Flight, Map, Weather)
  ├── AI/ML Intelligence Engines (Forecasting, Recs, Pricing, Churn, Fraud, Sentiment)
  └── Automation & Notification Engine
        │
        ├── PostgreSQL 16 (Primary transactional store, Alembic migrations)
        └── Redis 7 (Query caching, rate limiting, task coordination)
```

## Multi-Tenancy & Isolation

Every organization-owned entity includes an `organization_id` foreign key and tenant-scoped query enforcement. System administrators (`super_admin`) can oversee platform-level operations, while agency, hotel, and corporate users are strictly restricted to their own organization's data.

## Data Honesty & Adapter Design

External travel inventory, payment gateways, email relays, map providers, and weather feeds sit behind abstract adapter interfaces under `backend/app/services/adapters/`. Default sandbox adapters are deterministic, zero-cost, and explicitly flag generated records with `is_sandbox=True`.

## Security Principles

- Passwords hashed with salted PBKDF2-HMAC-SHA256 (or bcrypt where configured).
- Short-lived JWT access tokens and revocable refresh tokens.
- Zero raw payment card numbers, CVVs, or sensitive payment credentials stored.
- Sensitive travel documents (passports, visas, insurance policies) are access-controlled and audited.
- Dynamic pricing recommendations always require authorized human approval before altering commercial prices.
