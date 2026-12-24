# TravelSphere

**Enterprise Travel, Tourism, Booking and Business Intelligence Management Platform**

TravelSphere is a full-stack, modular, multi-tenant enterprise travel and tourism ecosystem integrating travel bookings, accommodation management, flights and ground transportation, intelligent itinerary planning, tour operations, customer relationship management, payments and financial accounting, travel agency operations, automation workflows, and AI/ML-powered business intelligence.

> **Sandbox & Synthetic Data Notice:** All seeded hotels, flights, tours, prices, bookings, and payment flows in development are clearly marked synthetic/sandbox records (`is_sandbox=True`) and are never presented as live external GDS/supplier inventory. Core functionality operates without mandatory paid API keys through replaceable provider adapters.

## Architecture Overview

- **Frontend:** React 19, TypeScript, Vite, Tailwind CSS, React Router, TanStack Query, Recharts, Vitest, Playwright
- **Backend:** Python, FastAPI, SQLAlchemy 2.x, Pydantic v2, Alembic, REST API (`/api/v1`)
- **Database & Cache:** PostgreSQL (primary production database), Redis (caching & background coordination, with safe in-memory fallback for standalone development)
- **AI / Machine Learning:** NumPy, Pandas, Scikit-learn (demand & revenue forecasting, hybrid recommendations, dynamic pricing suggestions, churn prediction, CLV/RFM segmentation, fraud anomaly detection, review sentiment analysis, destination intelligence)
- **Testing & DevOps:** Pytest, Vitest, Playwright, Docker, Docker Compose, GitHub Actions CI, CLOC

## Key Capabilities

| Area | Modules |
|---|---|
| **Core Travel Operations** | Centralized Booking Engine, Hotels & Rooms (ADR/RevPAR/Housekeeping), Flights & Airlines, Ground Transportation & Fleet, Tours & Packages, Destinations & Attractions, Multi-Day Itinerary Planner & PDF Export |
| **Business Management** | Travel CRM & Loyalty, Support Tickets, Suppliers & Contracts, Payments & Refunds (tokenized sandbox, zero raw card storage), Finance Ledger (P&L, Cash Flow, Commissions), Travel Documents (Passport/Visa/Insurance tracking), Employees & HR, Multi-Tenant Agencies & Branches |
| **Enterprise Suite** | Corporate Travel & Policies, Approval Workflows, Group Trips, Marketing Campaigns, Affiliate Partners, Tourism Events, Vouchers, Gift Packages, Subscriptions, Franchises, Knowledge Base, Compliance, Budget Planning |
| **BI & Analytics** | Executive Dashboard, Hotel/Travel/Financial/Agent Analytics, Market Research, CSV/Excel/PDF Exports, Scheduled Reports |
| **AI & Machine Learning** | Demand Forecasting, Revenue Forecasting, Hybrid Recommendations, Dynamic Pricing (human-approved), Churn Prediction, CLV/Segmentation, Fraud Detection, Sentiment Analysis, Destination Intelligence |
| **Automation & Security** | Event-driven Workflows, Retry/Execution History, Notifications Center, JWT + Refresh Auth, RBAC, MFA (TOTP), Tenant Isolation, Rate Limiting, Audit Logging |

## Repository Structure

```text
TravelSphere/
├── backend/              # FastAPI backend, ORM models, services, ML, Alembic, pytest
├── frontend/             # React + TypeScript + Vite dual-experience app & tests
├── docs/                 # Architecture, API, Database, Security, ML & Deployment docs
├── scripts/              # Verification, seeding, and CLOC reporting scripts
├── .github/workflows/    # CI/CD automation (PostgreSQL, Redis, Pytest, Vitest, Build)
└── docker-compose.yml    # Full-stack local orchestration
```

## Quick Start

See [docs/deployment.md](docs/deployment.md) and [docs/architecture.md](docs/architecture.md) for setup instructions.

```bash
# Copy environment template
cp .env.example .env

# Run with Docker Compose (PostgreSQL 16 + Redis 7 + Backend + Frontend)
docker compose up --build
```

## License

MIT License — Educational & Enterprise Reference Implementation.
