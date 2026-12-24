# REST API Reference

Base prefix: `/api/v1` (OpenAPI interactive docs available at `/docs` and `/redoc`).

| Router Prefix | Domain | Key Endpoints |
|---|---|---|
| `/auth` | Authentication & MFA | `POST /register`, `POST /login`, `POST /refresh`, `POST /logout`, `GET /me`, `POST /mfa/setup`, `POST /mfa/verify` |
| `/organizations` | Multi-Tenant Orgs | `GET /current`, `GET/POST /agencies`, `GET/POST /branches`, `GET/PUT /settings` |
| `/destinations` | Destinations CMS | `GET/POST /countries`, `GET/POST /`, `GET /{id}/attractions`, `GET/POST /{id}/reviews` |
| `/hotels` | Accommodations | `GET/POST /`, `GET/POST /{id}/categories`, `GET/POST /{id}/rooms`, `GET /{id}/availability`, `GET/POST /{id}/seasonal-rates`, `GET/POST /{id}/housekeeping` |
| `/hotel-analytics` | Hotel Revenue KPIs | `GET /{id}/kpis`, `GET /portfolio`, `GET /dynamic-quote` |
| `/hotel-frontdesk` | Front Desk Ops | `POST /{id}/rooms/{rid}/check-in`, `POST /{id}/rooms/{rid}/check-out`, `GET /{id}/room-summary` |
| `/flights` | Flights & Fares | `GET/POST /airlines`, `GET/POST /`, `GET /compare-fares`, `PATCH /{id}/cancel` |
| `/transport` | Ground Transport | `GET/POST /providers`, `GET/POST /vehicles`, `POST /vehicles/{id}/maintenance`, `GET/POST /drivers`, `GET/POST /transfers` |
| `/tours` | Tours & Packages | `GET/POST /`, `GET/POST /guides`, `GET/POST /{id}/schedules`, `GET /{id}/profitability`, `POST /{id}/reviews` |
| `/bookings` | Booking Engine | `GET/POST /`, `GET/PATCH /{id}`, `GET /{id}/cancellation-preview`, `POST /{id}/confirm`, `POST /{id}/cancel`, `POST /{id}/complete`, `GET/POST /policies` |
| `/booking-manifests` | Manifest Exports | `GET /{id}/csv` |
| `/itineraries` | Itinerary Planner | `GET/POST /`, `POST /{id}/days/{did}/items`, `GET /{id}/conflicts`, `POST /{id}/days/{did}/optimize`, `POST /{id}/share`, `GET /{id}/export-pdf` |
| `/crm` | Travel CRM | `GET/POST /customers`, `GET/POST /customers/{id}/communications`, `POST /customers/{id}/loyalty/adjust`, `GET/POST /inquiries`, `GET/POST/PATCH /tickets` |
| `/suppliers` | Suppliers & Contracts | `GET/POST /`, `GET/POST /contracts`, `GET /comparison` |
| `/finance` | Payments & P&L | `POST /payments/charge`, `GET /payments`, `POST /refunds`, `GET /invoices`, `GET/POST /expenses`, `GET/POST /commissions`, `POST /settlements`, `GET /summary` |
| `/finance-ops` | Finance Workflows | `PATCH /commissions/{id}/mark-paid`, `PATCH /expenses/{id}/status`, `GET /settlements`, `PATCH /settlements/{id}/mark-settled` |
| `/invoice-exports` | Invoice PDF | `GET /{id}/pdf` |
| `/documents` | Docs, Visa & Insurance | `GET/POST /`, `GET /expiring-soon`, `GET/POST /visas`, `PATCH /visas/{id}/status`, `GET/POST /insurance` |
| `/employees` | HR & Staff | `GET/POST /`, `POST /attendance`, `GET/POST/PATCH /leaves`, `GET/POST /tasks` |
| `/enterprise` | Corporate & Suite | `/corporate`, `/corporate/{id}/check-policy`, `/approvals`, `/groups`, `/campaigns`, `/affiliates`, `/vouchers`, `/events`, `/knowledge`, `/compliance`, `/budgets`, `/franchises` |
| `/voucher-redemptions` | Voucher Redemption | `POST /{code}/redeem` |
| `/moderation` | Review Moderation | `GET /reviews`, `PATCH /reviews/{entity}/{id}` |
| `/analytics` | BI Dashboards | `GET /executive`, `GET /agents`, `GET /tours`, `GET /financial` |
| `/bi-extended` | Extended BI | `/branches`, `/market-research`, `/tour-capacity`, `/flight-load-factor`, `/transport-maintenance-cost`, `/corporate-summary`, `/loyalty-summary`, `/hr-summary`, `/document-compliance-summary`, `/organization-overview` |
| `/reports` | Reports Export | `GET /export?report_type=bookings\|finance&fmt=csv\|xlsx\|pdf` |
| `/exports-extra` | RFM & Budget | `GET /crm-rfm.csv`, `GET /itineraries/{id}/budget-breakdown` |
| `/ml` | AI/ML Suite | `/forecast/demand`, `/forecast/revenue`, `/recommendations`, `/pricing/recommendations`, `/churn-and-clv`, `/fraud-alerts`, `/sentiment`, `/destination-intelligence` |
| `/automation` | Automation Engine | `GET/POST /notifications`, `PATCH /notifications/{id}/read`, `GET/POST /workflows`, `POST /workflows/{id}/run`, `GET /runs`, `POST /scan-reminders` |
| `/system` | System & Adapters | `GET /audit-logs`, `GET /weather`, `GET /geocode` |
