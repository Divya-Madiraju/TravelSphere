# Deployment & Local Execution Guide

## Prerequisites

- Docker & Docker Compose v2 (recommended for full PostgreSQL 16 + Redis 7 stack)
- Or local Python 3.11+ and Node.js 20+ for development mode

## 1. Docker Compose Deployment

```bash
cp .env.example .env
# Update SECRET_KEY and database credentials in .env
docker compose up --build -d
```

- Frontend SPA: `http://localhost`
- Backend API Docs (OpenAPI): `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/health`

## 2. Standalone Local Development

### Backend
```bash
cd backend
python -m venv .venv
# Activate venv, then:
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Seed Realistic Sandbox Data
```bash
cd backend
python -m app.seeds.run_seed
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

## 3. Running Automated Tests

```bash
cd backend && pytest
cd frontend && npm run typecheck && npm run test && npm run build
```

## 4. Database Migrations

```bash
cd backend
alembic upgrade head
```

Set `DATABASE_URL` to your PostgreSQL connection string for production migrations.
