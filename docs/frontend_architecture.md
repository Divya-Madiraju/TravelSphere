# Frontend Architecture & Design System

TravelSphere delivers **two distinct commercial experiences** inside one cohesive React 18 + TypeScript + Vite + Tailwind CSS single-page application:

1. **Traveller Portal (`/`):** Top-navigation discovery experience inspired by modern global travel products. Includes live destination/hotel/flight/tour/transport search, availability & seasonal rate checker, multi-day itinerary planner with route optimization & PDF export, booking checkout with sandbox tokenization, payment/invoice history, masked travel documents, profile/MFA, and support center.
2. **Enterprise Admin Console (`/admin`):** Structured dark-navy sidebar SaaS console covering Executive BI Dashboard, Report Exports (CSV/Excel/PDF), AI/ML Intelligence Hub (8 live models), Booking Operations, Hotels (ADR/RevPAR), Flights/Ground Transport, Tours/Destinations CMS, Travel CRM, Suppliers, Finance & P&L, Corporate & Enterprise Suite, Documents/Visa Desk, Employees/HR, Automation Workflows, and Security Audit Logs.

## Design System Tokens
- Primary Brand: Maritime Navy (`#0F2942`, `#081827`)
- Secondary Accent: Refined Teal (`#0D9488`)
- Daylight Surfaces: `#F8FAFC` app canvas, `#FFFFFF` cards with `#E2E8F0` borders
- Numeric Hygiene: `tabular-nums` on every KPI, price, ADR, RevPAR, percentage, and chart readout
- Data Honesty: Explicit `SandboxTag` badges mark all synthetic/demo records
