# Security & Compliance

## Authentication & Authorization
- Passwords hashed with salted **PBKDF2-HMAC-SHA256** (120,000 iterations) and verified via constant-time `hmac.compare_digest`.
- Short-lived JWT access tokens + rotating, revocable DB-backed refresh tokens.
- Optional **RFC 6238 TOTP MFA** setup and verification enforced at login when enabled.
- Strict Role-Based Access Control (`require_roles`) with 10 system roles (`super_admin`, `org_admin`, `agency_admin`, `hotel_manager`, `tour_operator`, `transport_manager`, `finance_manager`, `agent`, `corporate_admin`, `traveller`).
- Self-registration explicitly blocks elevating to `super_admin`.

## Multi-Tenant Isolation
- Every organization-scoped endpoint resolves and checks `organization_id`.
- Cross-tenant resource access attempts return `403 Forbidden`.
- Verified continuously via `backend/tests/test_cross_tenant_isolation.py`.

## Payment & Privacy Hygiene
- **Zero raw credit card numbers or CVVs** are accepted or stored. Payments use tokenized gateway adapter references (`tok_sandbox_ok`).
- Passport and travel document numbers are masked on ingestion (`****8942`).
- Dynamic pricing ML recommendations are strictly advisory and never auto-alter live commercial rates without authorized human approval.
- Security response headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy`) and sliding-window rate limiting enabled on all API routes.
