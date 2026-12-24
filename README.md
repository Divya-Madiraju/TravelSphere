# TravelSphere

**Enterprise Travel, Tourism, Booking and Business Intelligence Management Platform**

TravelSphere is a full-stack, multi-tenant travel and tourism software platform unifying travel bookings, hotel/accommodation management, flights & ground transportation, intelligent itinerary planning, tour operations, Travel CRM, tokenized payments & financial accounting, corporate travel, automation workflows, and AI/ML business intelligence.

> **Sandbox Data & Adapter Transparency:** Seeded demo inventory, prices, bookings, weather/map lookups, and payment flows run through zero-cost replaceable adapters and are explicitly flagged `is_sandbox=True` / `Sandbox Data`. No live charges or external GDS bookings occur.

## Technology Stack

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, React Router, TanStack Query, Recharts, Vitest, Playwright
- **Backend:** Python 3.12+/3.14, FastAPI, SQLAlchemy 2.x, Pydantic v2, Alembic, ReportLab, OpenPyXL
- **Database & Cache:** PostgreSQL 16 (primary), Redis 7 (caching & distributed locks with safe in-memory fallback)
- **AI / ML:** NumPy, Pandas, Scikit-learn (`Ridge`, `RandomForestClassifier`, `KMeans`, `IsolationForest`, `TfidfVectorizer`)
- **DevOps & CI:** Docker, Docker Compose, Nginx, GitHub Actions (real PostgreSQL 16 + Redis 7 services)

## Dual Experiences

| Experience | Key Workspaces |
|---|---|
| **Traveller Portal (`/`)** | Discovery Home (with AI Recommendations), Destinations & Attractions, Hotels & Live Availability, Flights & Fare Comparison, Ground Transport, Tour Packages, My Bookings (Sandbox Pay/Cancel), Multi-Day Itineraries (Conflict Check, Route Optimizer, PDF Export), Payments & PDF Invoices, Masked Travel Documents/Visa/Insurance, Profile & TOTP MFA, Support & Knowledge Base |
| **Enterprise Admin (`/admin`)** | Executive BI Dashboard, Analytics & CSV/Excel/PDF Exports, AI/ML Intelligence Hub (8 Models), Booking Operations, Hotels (Occupancy/ADR/RevPAR/Front-Desk), Flights & Transport Fleet, Tours & Destinations CMS, Travel CRM & Tickets, Suppliers & Contracts, Finance & P&L, Corporate Travel/Approvals/Groups/Campaigns/Vouchers/Franchises/Budgets/Compliance, Documents & Visa Desk, HR/Employees, Automation & Reminder Scanner, Security Audit Trail |

## Seeded Demo Accounts

Run `python -m app.seeds.run_seed` inside `backend/`:

| Role | Email | Password |
|---|---|---|
| Enterprise Admin | `admin@travelsphere.demo` | `DemoAdmin123!` |
| Travel Agent | `agent@travelsphere.demo` | `DemoAgent123!` |
| Hotel Manager | `hotel@travelsphere.demo` | `DemoHotel123!` |
| Traveller | `traveller@travelsphere.demo` | `DemoTrip123!` |

## Quick Start

### Option A: Docker Compose (PostgreSQL 16 + Redis 7 + FastAPI + Nginx)
```bash
cp .env.example .env
docker compose up --build -d
```

### Option B: Local Development
```bash
# Backend
cd backend
python -m venv .venv && .venv/Scripts/activate   # or source .venv/bin/activate
pip install -r requirements.txt
python -m app.seeds.run_seed
uvicorn app.main:app --reload --port 8000

# Frontend (new terminal)
cd frontend
npm install
npm run dev
```

## Verification Commands

```bash
cd backend && pytest
cd frontend && npm run typecheck && npm run test && npm run build
python scripts/verify_repo.py
python scripts/count_loc.py
```

## Documentation

- [Architecture](docs/architecture.md) · [ADRs](docs/adr.md)
- [REST API Reference](docs/api_reference.md) · [Database Schema](docs/database.md)
- [AI/ML Methodology](docs/ml_methodology.md) · [Security & Compliance](docs/security.md)
- [Frontend Design System](docs/frontend_architecture.md) · [User Guide](docs/user_guide.md)
- [Testing Guide](docs/testing.md) · [Deployment](docs/deployment.md) · [Runbook](docs/runbook.md)
