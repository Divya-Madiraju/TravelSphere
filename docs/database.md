# Database Schema & Indexing Guide

TravelSphere uses SQLAlchemy 2.x ORM with Alembic migrations targeting **PostgreSQL 16** in production (and SQLite for lightweight local development/testing).

## Domain Table Groups (45+ tables)

| Domain | Tables |
|---|---|
| Auth & RBAC | `users`, `roles`, `permissions`, `user_roles`, `role_permissions`, `user_sessions`, `mfa_configs` |
| Multi-Tenancy | `organizations`, `agencies`, `branches`, `organization_settings`, `audit_logs` |
| Catalog | `countries`, `cities`, `destinations`, `attractions`, `destination_reviews` |
| Hotels | `hotels`, `room_categories`, `hotel_rooms`, `room_availability`, `seasonal_rates`, `hotel_reviews`, `housekeeping_tasks` |
| Transport | `airlines`, `flights`, `transport_providers`, `vehicles`, `drivers`, `vehicle_maintenance_records`, `transfer_schedules` |
| Tours | `tour_guides`, `tour_packages`, `tour_schedules`, `tour_reviews` |
| Bookings | `cancellation_policies`, `bookings`, `booking_items`, `booking_passengers`, `booking_events` |
| Itineraries | `itineraries`, `itinerary_days`, `itinerary_items` |
| CRM & Support | `customers`, `communication_records`, `travel_inquiries`, `loyalty_accounts`, `loyalty_transactions`, `support_tickets` |
| Suppliers | `suppliers`, `supplier_contracts` |
| Finance | `payments`, `refunds`, `invoices`, `expenses`, `commissions`, `supplier_settlements` |
| Documents | `travel_documents`, `visa_applications`, `insurance_records` |
| HR / Staff | `employees`, `attendance_records`, `leave_requests`, `employee_tasks` |
| Enterprise | `corporate_accounts`, `approval_requests`, `group_trips`, `marketing_campaigns`, `affiliate_partners`, `travel_vouchers`, `tourism_events`, `knowledge_articles`, `compliance_records`, `budget_plans`, `franchises` |
| Automation | `notifications`, `automation_workflows`, `workflow_runs` |

## Key Constraints & Indexes

- Unique composite constraint `(organization_id, idempotency_key)` on `bookings` prevents duplicate submissions.
- Unique constraint `(room_id, stay_date)` on `room_availability` protects against double-booked rooms.
- Indexed `organization_id` foreign keys on every tenant-owned table for fast tenant-scoped queries.
- Foreign key cascade rules configured cleanly across all parent-child relationships.
