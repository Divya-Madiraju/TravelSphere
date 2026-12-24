# Testing & Quality Assurance Guide

## 1. Backend Suite (Pytest)
```bash
cd backend
pytest
```
Covers unit, API integration, cross-tenant isolation, RBAC authorization matrix, booking concurrency/idempotency, 10-step traveller lifecycle, AI/ML models, exports (CSV/Excel/PDF), and security headers.

## 2. Frontend Suite (Vitest + Testing Library)
```bash
cd frontend
npm run typecheck
npm run test
npm run build
```

## 3. End-to-End Suite (Playwright)
With backend and frontend running locally (and database seeded):
```bash
cd frontend
npx playwright test
```

## 4. CI Pipeline (GitHub Actions)
`.github/workflows/ci.yml` executes on every push and pull request against `main`, spinning up **PostgreSQL 16** and **Redis 7** service containers alongside Python 3.12 and Node.js 22.
