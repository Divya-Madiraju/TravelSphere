"""Deterministic realistic synthetic data seeder for TravelSphere (explicitly marked is_sandbox=True)."""
import random
from datetime import date, datetime, timedelta, timezone
from sqlalchemy.orm import Session
from app.core.database import Base, SessionLocal, engine
from app.core.security import hash_password
from app.models import (
    AffiliatePartner,
    Agency,
    Airline,
    ApprovalRequest,
    Attraction,
    AutomationWorkflow,
    Booking,
    BookingItem,
    BookingPassenger,
    Branch,
    BudgetPlan,
    CancellationPolicy,
    Commission,
    CommunicationRecord,
    ComplianceRecord,
    CorporateAccount,
    Country,
    Customer,
    Destination,
    DestinationReview,
    Driver,
    Employee,
    EmployeeTask,
    Expense,
    Flight,
    Franchise,
    GroupTrip,
    Hotel,
    HotelReview,
    HotelRoom,
    HousekeepingTask,
    InsuranceRecord,
    Invoice,
    Itinerary,
    ItineraryDay,
    ItineraryItem,
    KnowledgeArticle,
    LeaveRequest,
    LoyaltyAccount,
    MarketingCampaign,
    Notification,
    Organization,
    Payment,
    Refund,
    RoomAvailability,
    RoomCategory,
    SeasonalRate,
    Supplier,
    SupplierContract,
    SupportTicket,
    TourismEvent,
    TourGuide,
    TourPackage,
    TourReview,
    TourSchedule,
    TransferSchedule,
    TransportProvider,
    TravelDocument,
    TravelInquiry,
    TravelVoucher,
    User,
    Vehicle,
    VisaApplication,
)
from app.services.auth_service import ensure_system_roles


def seed_database(db: Session) -> dict[str, int]:
    """Idempotently populate realistic synthetic enterprise travel data (is_sandbox=True)."""
    if db.query(Organization).filter(Organization.slug == "travelsphere-global").first():
        return {"status": "already_seeded"}

    rng = random.Random(42)
    roles = ensure_system_roles(db)

    org = Organization(
        name="TravelSphere Global Holdings",
        slug="travelsphere-global",
        org_type="enterprise_agency",
        country="United States",
        currency="USD",
        contact_email="ops@travelsphere.demo",
    )
    org2 = Organization(
        name="Meridian Partner Voyages",
        slug="meridian-voyages",
        org_type="agency",
        country="United Kingdom",
        currency="GBP",
        contact_email="hello@meridian.demo",
    )
    db.add_all([org, org2])
    db.flush()

    agency = Agency(organization_id=org.id, name="TravelSphere Flagship Agency", code="TS-HQ", commission_rate=12.0, email="agency@travelsphere.demo", description="Primary multi-branch retail & corporate travel agency")
    agency2 = Agency(organization_id=org.id, name="Horizon Luxury Desk", code="TS-LUX", commission_rate=15.0, email="luxury@travelsphere.demo", description="Bespoke luxury itineraries and VIP concierge")
    db.add_all([agency, agency2])
    db.flush()

    b1 = Branch(organization_id=org.id, agency_id=agency.id, name="New York HQ", code="NYC-01", city="New York", country="USA", manager_name="Elena Brooks", is_headquarters=True)
    b2 = Branch(organization_id=org.id, agency_id=agency.id, name="London Europe Hub", code="LDN-01", city="London", country="UK", manager_name="Arthur Reid")
    b3 = Branch(organization_id=org.id, agency_id=agency.id, name="Singapore APAC Hub", code="SIN-01", city="Singapore", country="Singapore", manager_name="Maya Tan")
    db.add_all([b1, b2, b3])
    db.flush()

    admin_user = User(organization_id=org.id, email="admin@travelsphere.demo", full_name="Sophia Mercer", password_hash=hash_password("DemoAdmin123!"), is_verified=True, roles=[roles["org_admin"]])
    agent_user = User(organization_id=org.id, email="agent@travelsphere.demo", full_name="Liam Patel", password_hash=hash_password("DemoAgent123!"), is_verified=True, roles=[roles["agent"]])
    hotel_user = User(organization_id=org.id, email="hotel@travelsphere.demo", full_name="Claire Dupont", password_hash=hash_password("DemoHotel123!"), is_verified=True, roles=[roles["hotel_manager"]])
    traveller_user = User(organization_id=org.id, email="traveller@travelsphere.demo", full_name="Arjun Verma", password_hash=hash_password("DemoTrip123!"), is_verified=True, roles=[roles["traveller"]])
    org2_admin = User(organization_id=org2.id, email="admin@meridian.demo", full_name="Oliver Grant", password_hash=hash_password("Meridian123!"), is_verified=True, roles=[roles["org_admin"]])
    db.add_all([admin_user, agent_user, hotel_user, traveller_user, org2_admin])
    db.flush()

    countries = [
        Country(name="Japan", iso_code="JPN", region="East Asia", currency="JPY", language="Japanese"),
        Country(name="France", iso_code="FRA", region="Europe", currency="EUR", language="French"),
        Country(name="Indonesia", iso_code="IDN", region="Southeast Asia", currency="IDR", language="Indonesian"),
        Country(name="United Arab Emirates", iso_code="ARE", region="Middle East", currency="AED", language="Arabic"),
        Country(name="Italy", iso_code="ITA", region="Europe", currency="EUR", language="Italian"),
        Country(name="India", iso_code="IND", region="South Asia", currency="INR", language="English/Hindi"),
    ]
    db.add_all(countries)
    db.flush()

    dest_specs = [
        ("Kyoto Heritage", "Japan", "Kyoto", "cultural", "spring", 190.0, 94.0, 35.0116, 135.7681, True, "Historic temples, bamboo groves, kaiseki cuisine, and serene tea gardens."),
        ("Parisian Riviera", "France", "Paris", "luxury", "autumn", 280.0, 96.0, 48.8566, 2.3522, True, "Iconic architecture, world-class museums, river cruises, and fine dining."),
        ("Ubud & Bali Coast", "Indonesia", "Bali", "beach", "summer", 115.0, 91.0, -8.3405, 115.0920, True, "Lush rice terraces, cliffside sunsets, surf breaks, and wellness retreats."),
        ("Dubai Skyline", "United Arab Emirates", "Dubai", "luxury", "winter", 310.0, 93.0, 25.2048, 55.2708, True, "Futuristic architecture, desert safaris, marina cruises, and grand shopping."),
        ("Amalfi & Rome Classic", "Italy", "Rome", "cultural", "spring", 230.0, 90.0, 41.9028, 12.4964, True, "Ancient ruins, coastal cliff villages, vineyards, and artisan gelato."),
        ("Jaipur Royal Circuit", "India", "Jaipur", "heritage", "winter", 95.0, 86.0, 26.9124, 75.7873, False, "Sandstone palaces, desert forts, vibrant bazaars, and royal hospitality."),
        ("Tokyo Neon & Zen", "Japan", "Tokyo", "city", "spring", 215.0, 95.0, 35.6762, 139.6503, True, "Cutting-edge districts paired with serene shrines and Michelin street food."),
        ("Goa Coastal Escape", "India", "Goa", "beach", "winter", 85.0, 82.0, 15.2993, 74.1240, False, "Golden beaches, Portuguese heritage villas, spice farms, and seafood."),
    ]
    destinations: list[Destination] = []
    for name, ctry, city, cat, season, budget, pop, lat, lon, feat, desc in dest_specs:
        d = Destination(
            name=name, country_name=ctry, city_name=city, category=cat, best_season=season,
            average_daily_budget=budget, popularity_score=pop, rating=round(rng.uniform(4.4, 4.9), 2),
            latitude=lat, longitude=lon, is_featured=feat, description=desc, is_sandbox=True,
        )
        db.add(d)
        db.flush()
        destinations.append(d)
        db.add(Attraction(destination_id=d.id, name=f"{city} Signature Landmark", category="landmark", entry_fee=25.0, duration_hours=2.5, rating=4.7, latitude=lat + 0.01, longitude=lon + 0.01, is_sandbox=True))
        db.add(Attraction(destination_id=d.id, name=f"{city} Cultural Quarter Walk", category="cultural", entry_fee=15.0, duration_hours=3.0, rating=4.6, latitude=lat - 0.01, longitude=lon + 0.02, is_sandbox=True))
        db.add(DestinationReview(destination_id=d.id, reviewer_name="Sarah K.", rating=5, title="Memorable stay", comment="Amazing cultural vibe, clean streets, and friendly guides throughout."))

    # Hotels & Rooms
    hotel_specs = [
        ("Kamo River Ryokan Hotel", "Kyoto", "Japan", 5, 290.0, destinations[0].id),
        ("Le Jardin Grand Paris", "Paris", "France", 5, 360.0, destinations[1].id),
        ("Ubud Canopy Sanctuary", "Bali", "Indonesia", 4, 175.0, destinations[2].id),
        ("Marina Horizon Tower", "Dubai", "United Arab Emirates", 5, 340.0, destinations[3].id),
        ("Trastevere Palazzo", "Rome", "Italy", 4, 240.0, destinations[4].id),
        ("Amber Courtyard Suites", "Jaipur", "India", 4, 130.0, destinations[5].id),
    ]
    all_rooms: list[HotelRoom] = []
    hotels: list[Hotel] = []
    for hname, city, ctry, stars, base_price, dest_id in hotel_specs:
        h = Hotel(
            organization_id=org.id, destination_id=dest_id, name=hname, city=city, country=ctry,
            address=f"100 Central Ave, {city}", star_rating=stars, guest_rating=round(rng.uniform(4.2, 4.9), 2),
            description=f"Demo sandbox {stars}-star property in {city} with curated guest amenities.",
            amenities=["Wi-Fi", "Breakfast", "Pool", "Spa", "Airport Shuttle"], is_sandbox=True,
        )
        db.add(h)
        db.flush()
        hotels.append(h)
        c1 = RoomCategory(hotel_id=h.id, name="Deluxe King", base_price=base_price, max_occupancy=2, bed_type="King", size_sqm=36)
        c2 = RoomCategory(hotel_id=h.id, name="Executive Suite", base_price=round(base_price * 1.65, 2), max_occupancy=4, bed_type="King + Sofa", size_sqm=62)
        db.add_all([c1, c2])
        db.flush()
        for num in ("101", "102", "201", "202"):
            rm = HotelRoom(hotel_id=h.id, category_id=c1.id if num.startswith("1") else c2.id, room_number=num, floor=int(num[0]), housekeeping_status="clean" if num != "202" else "inspecting")
            db.add(rm)
            db.flush()
            all_rooms.append(rm)
        db.add(SeasonalRate(hotel_id=h.id, name="Winter Peak", start_date=date.today(), end_date=date.today() + timedelta(days=45), multiplier=1.2))
        db.add(HotelReview(hotel_id=h.id, guest_name="Daniel W.", rating=5, title="Spotless and calm", comment="Excellent clean spacious rooms, wonderful breakfast, and helpful staff."))
        db.add(HotelReview(hotel_id=h.id, guest_name="Mona L.", rating=2, title="Minor delay", comment="Check-in was slow and room was cold on arrival, late response from desk."))
        db.add(HousekeepingTask(hotel_id=h.id, room_id=all_rooms[-1].id, assigned_to="Team A", task_type="turnover", status="pending", notes="VIP arrival at 15:00"))

    # Airlines & Flights
    airlines = [
        Airline(name="AeroNova International", iata_code="AN", country="Singapore", alliance="GlobalOne", is_sandbox=True),
        Airline(name="SkyMeridian Air", iata_code="SM", country="France", alliance="EuroLink", is_sandbox=True),
        Airline(name="IndiHorizon Airlines", iata_code="IH", country="India", alliance="AsiaConnect", is_sandbox=True),
        Airline(name="PacificCrest Airways", iata_code="PC", country="Japan", alliance="GlobalOne", is_sandbox=True),
    ]
    db.add_all(airlines)
    db.flush()
    routes = [
        ("JFK", "New York", "CDG", "Paris", 440, 680.0),
        ("LHR", "London", "DXB", "Dubai", 410, 520.0),
        ("DEL", "Delhi", "SIN", "Singapore", 330, 340.0),
        ("SIN", "Singapore", "HND", "Tokyo", 420, 490.0),
        ("CDG", "Paris", "FCO", "Rome", 125, 195.0),
        ("BOM", "Mumbai", "DPS", "Bali", 480, 410.0),
    ]
    flights: list[Flight] = []
    base_dep = datetime.now(timezone.utc) + timedelta(days=3)
    for i, (oc, ocity, dc, dcity, dur, fare) in enumerate(routes):
        for offset in (0, 2):
            dep = base_dep + timedelta(days=i + offset, hours=8 + offset * 3)
            fl = Flight(
                organization_id=org.id, airline_id=airlines[(i + offset) % len(airlines)].id,
                flight_number=f"{airlines[(i + offset) % len(airlines)].iata_code}{100 + i * 10 + offset}",
                origin_code=oc, origin_city=ocity, destination_code=dc, destination_city=dcity,
                departure_at=dep, arrival_at=dep + timedelta(minutes=dur), duration_minutes=dur,
                aircraft="A350-900" if dur > 300 else "A320neo",
                cabin_class="business" if offset == 2 else "economy",
                fare_price=round(fare * (2.1 if offset == 2 else 1.0), 2),
                seats_total=180, seats_available=140 - i * 8, is_sandbox=True,
            )
            db.add(fl)
            flights.append(fl)
    db.flush()

    # Ground Transport
    tp_specs = [
        ("Swift CDG Transfers", "airport_transfer", "Paris", "France", 85.0),
        ("Kyoto Chauffeur Cars", "private", "Kyoto", "Japan", 140.0),
        ("Bali Island Rentals", "rental", "Bali", "Indonesia", 45.0),
        ("EuroRail Express Desk", "train", "Rome", "Italy", 65.0),
    ]
    for name, stype, city, ctry, rate in tp_specs:
        tp = TransportProvider(organization_id=org.id, name=name, service_type=stype, city=city, country=ctry, base_rate=rate, is_sandbox=True)
        db.add(tp)
        db.flush()
        v = Vehicle(organization_id=org.id, provider_id=tp.id, registration_no=f"{ctry[:2].upper()}-{rng.randint(100,999)}", vehicle_type="suv" if stype != "train" else "rail_car", make_model="Mercedes EQV" if stype != "train" else "High-Speed Coach", capacity=6, daily_rate=rate * 1.4)
        dr = Driver(organization_id=org.id, provider_id=tp.id, full_name=f"{city} Pro Driver", license_number=f"LIC-{rng.randint(1000,9999)}", phone="+1-555-0144")
        db.add_all([v, dr])
        db.flush()
        db.add(TransferSchedule(organization_id=org.id, provider_id=tp.id, vehicle_id=v.id, driver_id=dr.id, service_type=stype, pickup_location=f"{city} Airport", dropoff_location=f"{city} City Center", pickup_at=base_dep + timedelta(days=1), passengers=2, price=rate, is_sandbox=True))

    # Tours & Packages
    guide1 = TourGuide(organization_id=org.id, full_name="Kenji Takahashi", languages="English, Japanese", specialty="cultural", rating=4.9)
    guide2 = TourGuide(organization_id=org.id, full_name="Isabella Rossi", languages="English, Italian, French", specialty="heritage", rating=4.8)
    db.add_all([guide1, guide2])
    db.flush()
    tour_specs = [
        ("Kyoto & Tokyo Cultural Odyssey", "JP-CULT-7", "cultural", "international", 7, 1890.0, 1180.0, 8.0, destinations[0].id),
        ("Paris & Amalfi Romance", "EU-HONEY-8", "honeymoon", "international", 8, 2650.0, 1720.0, 5.0, destinations[1].id),
        ("Bali Wellness & Surf Retreat", "ID-ADV-5", "adventure", "international", 5, 980.0, 590.0, 12.0, destinations[2].id),
        ("Dubai Luxury Desert & Marina", "AE-LUX-4", "family", "international", 4, 1520.0, 940.0, 0.0, destinations[3].id),
        ("Rajasthan Royal Forts Circuit", "IN-HER-6", "cultural", "domestic", 6, 740.0, 460.0, 10.0, destinations[5].id),
    ]
    tour_schedules: list[TourSchedule] = []
    for title, code, cat, scope, days, price, cost, disc, did in tour_specs:
        pkg = TourPackage(
            organization_id=org.id, destination_id=did, title=title, code=code, category=cat, scope=scope,
            duration_days=days, base_price=price, cost_per_guest=cost, discount_percent=disc,
            inclusions=["Boutique hotel", "Daily breakfast", "Local guide", "Airport transfers"],
            highlights=["Small group", "Flexible cancellation", "Sandbox demo package"],
            description=f"Curated {days}-day {cat} package with verified demo itinerary.", is_sandbox=True,
        )
        db.add(pkg)
        db.flush()
        sc = TourSchedule(package_id=pkg.id, guide_id=guide1.id if "Japan" in title or "Kyoto" in title else guide2.id, start_date=date.today() + timedelta(days=20), end_date=date.today() + timedelta(days=20 + days), capacity=16, booked_count=rng.randint(6, 14))
        db.add(sc)
        db.flush()
        tour_schedules.append(sc)
        db.add(TourReview(package_id=pkg.id, reviewer_name="Ananya S.", rating=5, comment="Well paced, unforgettable landmarks, and fantastic tour guide!"))

    # Suppliers
    sup_specs = [
        ("GlobalBeds Hospitality Group", "hotel", "UK", 14.0, 4.8, 96.0),
        ("AeroLink Consolidator", "airline", "Singapore", 9.0, 4.6, 94.0),
        ("VelvetTransfers Network", "transport", "France", 12.0, 4.5, 91.0),
        ("Heritage Trails DMC", "tour_operator", "Japan", 16.0, 4.9, 98.0),
    ]
    for sname, stype, ctry, comm, rat, rel in sup_specs:
        sup = Supplier(organization_id=org.id, name=sname, supplier_type=stype, country=ctry, commission_rate=comm, rating=rat, reliability_score=rel, contact_email=f"partners@{sname.lower().replace(' ', '')}.demo")
        db.add(sup)
        db.flush()
        db.add(SupplierContract(organization_id=org.id, supplier_id=sup.id, contract_code=f"CTR-{rng.randint(100,999)}", start_date=date.today() - timedelta(days=60), end_date=date.today() + timedelta(days=305), commission_percent=comm, payment_terms="Net 30"))

    # Customers, Loyalty, Inquiries, Support
    customer_names = [
        ("Nikhil Rao", "vip", 6, 14200, 0, 4.9, 14),
        ("Emma Watson-Lee", "corporate", 9, 21800, 1, 4.7, 21),
        ("Mateo Silva", "family", 3, 5600, 0, 4.5, 45),
        ("Hannah Chen", "leisure", 2, 2400, 1, 4.1, 130),
        ("Omar Al-Mansoor", "vip", 5, 18900, 0, 4.8, 19),
        ("Grace Kim", "at_risk", 1, 950, 3, 2.3, 210),
        ("Lucas Meyer", "corporate", 4, 8800, 0, 4.6, 38),
        ("Zara Ahmed", "at_risk", 1, 1100, 2, 2.8, 185),
        ("Noah Brooks", "leisure", 3, 4100, 0, 4.4, 55),
        ("Kavya Iyer", "family", 4, 7200, 1, 4.6, 32),
    ]
    customers: list[Customer] = []
    for cname, seg, cnt, spend, cancels, sat, days_ago in customer_names:
        cust = Customer(
            organization_id=org.id, full_name=cname, email=f"{cname.lower().replace(' ', '.')}@traveller.demo",
            segment=seg, preferred_categories=["cultural", "luxury"] if seg == "vip" else ["family", "beach"],
            preferred_budget_tier="luxury" if spend > 10000 else "mid_range",
            total_bookings=cnt, total_spend=float(spend), cancellation_count=cancels, satisfaction_score=sat,
            last_booking_at=datetime.now(timezone.utc) - timedelta(days=days_ago),
        )
        db.add(cust)
        db.flush()
        customers.append(cust)
        pts = int(spend * 1.1)
        tier = "diamond" if pts >= 25000 else ("platinum" if pts >= 10000 else ("gold" if pts >= 3000 else "silver"))
        db.add(LoyaltyAccount(organization_id=org.id, customer_id=cust.id, tier=tier, points_balance=pts, lifetime_points=pts))
    db.add(CommunicationRecord(organization_id=org.id, customer_id=customers[0].id, channel="email", subject="Autumn Kyoto Suite Options", summary="Shared curated boutique ryokan shortlist."))
    db.add(TravelInquiry(organization_id=org.id, name="Rohan Mehta", email="rohan@demo.example", destination="Amalfi Coast", budget_estimate=4800, travelers_count=2, assigned_agent="Liam Patel", follow_up_date=date.today() + timedelta(days=2)))
    db.add(SupportTicket(organization_id=org.id, user_id=traveller_user.id, customer_id=customers[5].id, ticket_type="complaint", subject="Delayed airport transfer confirmation", description="Requested voucher re-send 24 hours prior to arrival.", priority="high", status="open"))

    # Employees
    emps = [
        Employee(organization_id=org.id, branch_id=b1.id, full_name="Liam Patel", email="agent@travelsphere.demo", role_title="Senior Travel Consultant", department="Sales", salary=78000, commission_rate=7.5, sales_total=142500, hire_date=date(2023, 3, 12)),
        Employee(organization_id=org.id, branch_id=b2.id, full_name="Sophie Laurent", email="sophie@travelsphere.demo", role_title="Corporate Account Lead", department="Corporate", salary=92000, commission_rate=6.0, sales_total=218000, hire_date=date(2022, 7, 1)),
        Employee(organization_id=org.id, branch_id=b3.id, full_name="Riku Sato", email="riku@travelsphere.demo", role_title="Tour Operations Specialist", department="Operations", salary=70000, commission_rate=5.0, sales_total=89000, hire_date=date(2024, 1, 15)),
    ]
    db.add_all(emps)
    db.flush()
    db.add(LeaveRequest(organization_id=org.id, employee_id=emps[2].id, leave_type="annual", start_date=date.today() + timedelta(days=14), end_date=date.today() + timedelta(days=18), reason="Family holiday", status="pending"))
    db.add(EmployeeTask(organization_id=org.id, employee_id=emps[0].id, title="Confirm group flight block for Q3 summit", priority="high", status="in_progress"))

    # Cancellation policy + 18 historical bookings across 12 months (drives real BI & ML forecasts)
    pol = CancellationPolicy(organization_id=org.id, name="Standard Flexible 48h", free_cancel_hours=48, penalty_percent_before=0.0, penalty_percent_after=20.0)
    db.add(pol)
    db.flush()

    now = datetime.now(timezone.utc)
    for idx in range(18):
        months_back = 17 - idx
        created = now - timedelta(days=months_back * 28)
        cust = customers[idx % len(customers)]
        subtotal = round(650.0 + (idx % 5) * 380.0 + rng.randint(50, 420), 2)
        tax = round(subtotal * 0.08, 2)
        disc = round(subtotal * (0.45 if idx == 15 else 0.05), 2)  # idx=15 creates genuine anomaly for fraud detector!
        total = round(subtotal - disc + tax, 2)
        b_status = "cancelled" if idx in (4, 11) else ("pending" if idx == 17 else "confirmed")
        bk = Booking(
            organization_id=org.id,
            user_id=traveller_user.id if idx in (16, 17) else admin_user.id,
            customer_id=cust.id,
            branch_id=[b1.id, b2.id, b3.id][idx % 3],
            cancellation_policy_id=pol.id,
            reference_code=f"TS-DEMO-{1000 + idx}",
            booking_type=["individual", "family", "corporate", "group"][idx % 4],
            status=b_status,
            subtotal=subtotal,
            tax_amount=tax,
            discount_amount=disc,
            total_amount=total,
            paid_amount=total if b_status == "confirmed" else 0.0,
            refunded_amount=round(total * 0.92, 2) if idx == 15 else 0.0,
            travel_start_date=(created + timedelta(days=25)).date(),
            travel_end_date=(created + timedelta(days=30)).date(),
            created_at=created,
            updated_at=created,
            is_sandbox=True,
        )
        bk.items.append(BookingItem(
            service_type="tour" if idx % 2 == 0 else "hotel",
            service_id=tour_schedules[idx % len(tour_schedules)].id if idx % 2 == 0 else all_rooms[idx % len(all_rooms)].id,
            title=f"Sandbox Package #{idx + 1}" if idx % 2 == 0 else f"Sandbox Stay #{idx + 1}",
            quantity=1, unit_price=subtotal, total_price=subtotal, is_sandbox=True,
        ))
        bk.passengers.append(BookingPassenger(full_name=cust.full_name, passenger_type="adult", email=cust.email))
        db.add(bk)
        db.flush()
        if b_status == "confirmed":
            pay = Payment(
                organization_id=org.id, booking_id=bk.id, user_id=bk.user_id,
                transaction_ref=f"SBX-SEED-{1000 + idx}", provider="sandbox",
                amount=total, status="succeeded", paid_at=created, is_sandbox=True,
            )
            db.add(pay)
            db.flush()
            db.add(Invoice(
                organization_id=org.id, booking_id=bk.id, invoice_number=f"INV-SEED-{1000 + idx}",
                issue_date=created.date(), due_date=(created + timedelta(days=7)).date(),
                subtotal=subtotal, tax_amount=tax, discount_amount=disc, total_amount=total, status="paid",
            ))
            db.add(Commission(organization_id=org.id, booking_id=bk.id, recipient_name="Liam Patel", rate_percent=8.0, amount=round(total * 0.08, 2), is_paid=idx < 14))
            if idx == 15:
                db.add(Refund(organization_id=org.id, booking_id=bk.id, payment_id=pay.id, refund_ref=f"RF-SEED-{idx}", amount=round(total * 0.92, 2), reason="Suspicious rapid cancellation test case", is_sandbox=True))

    # Expenses
    for cat, vend, amt in [("marketing", "GlobalAds", 4200.0), ("payroll", "Staff Ops", 14500.0), ("tech", "Cloud Infra", 1850.0), ("operations", "Branch Leases", 3600.0)]:
        db.add(Expense(organization_id=org.id, category=cat, vendor=vend, amount=amt, expense_date=date.today() - timedelta(days=10)))

    # Mark a few room nights sold for live ADR/RevPAR charts
    for r_idx, rm in enumerate(all_rooms[:8]):
        for d_off in range(1, 10 + (r_idx % 6)):
            db.add(RoomAvailability(room_id=rm.id, stay_date=date.today() + timedelta(days=d_off - 4), is_available=False, price_override=190.0 + r_idx * 22.0))

    # Itinerary
    itin = Itinerary(organization_id=org.id, user_id=traveller_user.id, title="Kyoto & Tokyo Spring Discovery", destinations_csv="Kyoto,Tokyo", start_date=date.today() + timedelta(days=18), end_date=date.today() + timedelta(days=20), budget_limit=2200.0, estimated_cost=640.0, travelers_count=2)
    db.add(itin)
    db.flush()
    d1 = ItineraryDay(itinerary_id=itin.id, day_number=1, plan_date=itin.start_date, city="Kyoto", theme="Temples & Tea")
    d2 = ItineraryDay(itinerary_id=itin.id, day_number=2, plan_date=itin.start_date + timedelta(days=1), city="Tokyo", theme="Shibuya & Skyline")
    db.add_all([d1, d2])
    db.flush()
    db.add_all([
        ItineraryItem(day_id=d1.id, title="Fushimi Inari Sunrise Walk", category="sightseeing", location="Fushimi", start_time="08:00", end_time="10:30", estimated_cost=0.0, latitude=34.9671, longitude=135.7727, sequence_order=1),
        ItineraryItem(day_id=d1.id, title="Private Matcha Ceremony", category="activity", location="Gion", start_time="13:00", end_time="14:30", estimated_cost=90.0, latitude=35.0037, longitude=135.7785, sequence_order=2),
        ItineraryItem(day_id=d2.id, title="Shinkansen Express Transfer", category="transport", location="Kyoto Station", start_time="09:00", end_time="11:30", estimated_cost=260.0, latitude=35.6812, longitude=139.7671, sequence_order=1),
        ItineraryItem(day_id=d2.id, title="Boutique Shibuya Check-in", category="hotel", location="Shibuya", start_time="14:00", end_time="15:00", estimated_cost=290.0, latitude=35.6595, longitude=139.7005, sequence_order=2),
    ])

    # Documents, Visa, Insurance
    db.add(TravelDocument(organization_id=org.id, user_id=traveller_user.id, document_type="passport", document_number_masked="****8942", issuing_country="India", expiry_date=date.today() + timedelta(days=145), status="valid"))
    db.add(VisaApplication(organization_id=org.id, user_id=traveller_user.id, applicant_name="Arjun Verma", destination_country="Japan", visa_type="tourist", intended_travel_date=date.today() + timedelta(days=18), status="under_review", service_fee=65.0))
    db.add(InsuranceRecord(organization_id=org.id, user_id=traveller_user.id, provider_name="SafeJourney Cover (Demo)", policy_reference="SJ-DEMO-771", coverage_amount=100000.0, premium_amount=89.0, valid_from=date.today() + timedelta(days=18), valid_until=date.today() + timedelta(days=25)))

    # Enterprise modules
    corp = CorporateAccount(organization_id=org.id, company_name="Vanguard BioSystems", account_code="VBS-CORP", annual_budget=250000.0, spent_amount=64200.0, policy_max_hotel_nightly=300.0, policy_max_flight_fare=1400.0, requires_approval_above=1800.0, contact_email="travel@vanguard.demo")
    db.add(corp)
    db.flush()
    db.add(ApprovalRequest(organization_id=org.id, corporate_account_id=corp.id, requester_name="Marcus Reid", request_type="booking", amount=2450.0, reason="Q4 Tokyo Client Summit", status="pending"))
    db.add(GroupTrip(organization_id=org.id, name="APAC Leadership Retreat", organizer_name="Elena Brooks", destination="Bali", start_date=date.today() + timedelta(days=40), end_date=date.today() + timedelta(days=45), headcount=28, group_discount_pct=15.0, estimated_total=46800.0))
    db.add(MarketingCampaign(organization_id=org.id, name="Spring Cherry Blossom Early Bird", channel="email", target_segment="vip", budget=3500.0, conversions=48, revenue_attributed=68400.0))
    db.add(AffiliatePartner(organization_id=org.id, name="Wanderlust Collective Blog", code="WANDER10", commission_percent=8.0, referrals_count=34, total_commission_earned=4120.0))
    db.add(TravelVoucher(organization_id=org.id, code="WELCOME15", voucher_type="discount", discount_value=15.0, is_percent=True, min_booking_amount=300.0, max_redemptions=500, times_redeemed=82))
    db.add(TourismEvent(organization_id=org.id, name="Kyoto Autumn Lantern Festival", city="Kyoto", category="cultural", event_date=date.today() + timedelta(days=30), expected_attendance=12000, ticket_price=35.0))
    db.add(KnowledgeArticle(organization_id=org.id, title="Flexible Cancellation & Refund Policy", category="bookings", content="Bookings cancelled 7+ days before departure qualify for full refund under standard flexible terms. Sandbox payments never charge real cards.", tags=["cancellation", "refunds"]))
    db.add(KnowledgeArticle(organization_id=org.id, title="Passport Validity Guidance", category="documents", content="Most international destinations require at least 6 months passport validity past return date.", tags=["passport", "visa"]))
    db.add(ComplianceRecord(organization_id=org.id, title="PCI-DSS Tokenization Check", framework="PCI-DSS", owner="Security Office", status="compliant", notes="Zero raw card numbers or CVVs stored."))
    db.add(BudgetPlan(organization_id=org.id, name="FY2027 Operations & Growth", fiscal_year=2027, department="Operations", allocated_amount=180000.0, actual_amount=62400.0))
    db.add(Franchise(organization_id=org.id, name="TravelSphere Iberia", region="Southern Europe", owner_name="Carlos Vega", royalty_percent=7.0, revenue_ytd=312000.0))

    # Automation & Notifications
    db.add(AutomationWorkflow(organization_id=org.id, name="48h Hotel Check-in Reminder", trigger_event="checkin_48h", action_type="notify_email", runs_count=14))
    db.add(AutomationWorkflow(organization_id=org.id, name="Passport Expiry Alert (180d)", trigger_event="document_expiry", action_type="notify_in_app", runs_count=6))
    db.add(AutomationWorkflow(organization_id=org.id, name="High-Value Refund Manager Approval", trigger_event="refund_requested", action_type="approval_gate", requires_approval=True, runs_count=2))
    db.add(Notification(organization_id=org.id, user_id=admin_user.id, category="alert", title="Sandbox Demo Data Ready", message="All seeded inventory, bookings, and payment records are synthetic demo entries marked is_sandbox=true."))

    db.commit()
    return {"status": "seeded", "organizations": 2, "destinations": len(destinations), "hotels": len(hotels), "bookings": 18}


def run() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        result = seed_database(db)
        print(f"Seed result: {result}")


if __name__ == "__main__":
    run()
