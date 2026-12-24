# Architecture Decision Records (ADR)

## ADR-001: Modular Monolith with FastAPI + SQLAlchemy 2.x
**Context:** Enterprise travel platforms require tight transactional integrity across bookings, inventory locks, payments, invoices, and ledger entries.  
**Decision:** Build a layered modular monolith with 29 domain routers and explicit service boundaries rather than premature microservices.  
**Outcome:** ACID transactions prevent double-booking and partial payment states while keeping deployments simple.

## ADR-002: Replaceable Provider Adapters with Zero-Cost Sandbox Defaults
**Decision:** Isolate Payment, Email, Map, and Weather providers behind abstract interfaces under `backend/app/services/adapters.py`.  
**Outcome:** Core functionality runs without mandatory paid API keys while clearly flagging synthetic records via `is_sandbox=True`.

## ADR-003: Human-in-the-Loop Dynamic Pricing & Fraud Alerts
**Decision:** AI/ML pricing suggestions and fraud flags are strictly advisory and require authorized human review before altering commercial rates or cancelling bookings.

## ADR-004: Zero Raw Card / CVV Storage & Masked Document Metadata
**Decision:** Payment endpoints accept only tokenized references; travel documents mask numbers on ingestion (`****8942`).
