# Local & Production Operations Runbook

## Database Seed & Reset (Development Only)
```bash
cd backend
python -m app.seeds.run_seed
```
The seeder is idempotent and tags synthetic inventory records with `is_sandbox=True`.

## Backup & Restore (PostgreSQL)
```bash
pg_dump -U travelsphere -Fc travelsphere > travelsphere_backup.dump
pg_restore -U travelsphere -d travelsphere --clean travelsphere_backup.dump
```

## Health & Smoke Verification
```bash
curl http://localhost:8000/health
curl http://localhost:8000/api/v1/meta
python scripts/count_loc.py
```

## Production Hardening Checklist
- Set a cryptographically random `SECRET_KEY` (32+ bytes).
- Configure `DATABASE_URL` to PostgreSQL 16 with SSL enabled.
- Enable `ENABLE_REDIS=true` with a password-protected Redis 7 instance.
- Restrict `CORS_ORIGINS` strictly to production HTTPS domains.
- Terminate TLS at your load balancer or reverse proxy.
