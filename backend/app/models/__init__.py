"""TravelSphere SQLAlchemy ORM models."""
from app.core.database import Base
from app.models.organization import Organization, Agency, Branch, OrganizationSetting
from app.models.auth import User, Role, Permission, UserSession, MFAConfig
from app.models.audit import AuditLog
from app.models.destination import Country, City, Destination, Attraction, DestinationReview
from app.models.hotel import Hotel, RoomCategory, HotelRoom, RoomAvailability, SeasonalRate, HotelReview, HousekeepingTask
from app.models.transport import Airline, Flight, TransportProvider, Vehicle, Driver, VehicleMaintenanceRecord, TransferSchedule
from app.models.tour import TourGuide, TourPackage, TourSchedule, TourReview
from app.models.booking import CancellationPolicy, Booking, BookingItem, BookingPassenger, BookingEvent
from app.models.itinerary import Itinerary, ItineraryDay, ItineraryItem
from app.models.crm import Customer, CommunicationRecord, TravelInquiry, LoyaltyAccount, LoyaltyTransaction, SupportTicket
from app.models.supplier import Supplier, SupplierContract
from app.models.finance import Payment, Refund, Invoice, Expense, Commission, SupplierSettlement
from app.models.document import TravelDocument, VisaApplication, InsuranceRecord
from app.models.employee import Employee, AttendanceRecord, LeaveRequest, EmployeeTask
from app.models.enterprise import (
    CorporateAccount, ApprovalRequest, GroupTrip, MarketingCampaign, AffiliatePartner,
    TravelVoucher, TourismEvent, KnowledgeArticle, ComplianceRecord, BudgetPlan, Franchise,
)
from app.models.automation import Notification, AutomationWorkflow, WorkflowRun

__all__ = [
    "Base", "Organization", "Agency", "Branch", "OrganizationSetting",
    "User", "Role", "Permission", "UserSession", "MFAConfig", "AuditLog",
    "Country", "City", "Destination", "Attraction", "DestinationReview",
    "Hotel", "RoomCategory", "HotelRoom", "RoomAvailability", "SeasonalRate", "HotelReview", "HousekeepingTask",
    "Airline", "Flight", "TransportProvider", "Vehicle", "Driver", "VehicleMaintenanceRecord", "TransferSchedule",
    "TourGuide", "TourPackage", "TourSchedule", "TourReview",
    "CancellationPolicy", "Booking", "BookingItem", "BookingPassenger", "BookingEvent",
    "Itinerary", "ItineraryDay", "ItineraryItem",
    "Customer", "CommunicationRecord", "TravelInquiry", "LoyaltyAccount", "LoyaltyTransaction", "SupportTicket",
    "Supplier", "SupplierContract",
    "Payment", "Refund", "Invoice", "Expense", "Commission", "SupplierSettlement",
    "TravelDocument", "VisaApplication", "InsuranceRecord",
    "Employee", "AttendanceRecord", "LeaveRequest", "EmployeeTask",
    "CorporateAccount", "ApprovalRequest", "GroupTrip", "MarketingCampaign", "AffiliatePartner",
    "TravelVoucher", "TourismEvent", "KnowledgeArticle", "ComplianceRecord", "BudgetPlan", "Franchise",
    "Notification", "AutomationWorkflow", "WorkflowRun",
]
