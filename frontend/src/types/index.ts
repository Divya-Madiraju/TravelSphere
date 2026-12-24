export interface User {
  id: string;
  email: string;
  full_name: string;
  phone?: string | null;
  organization_id?: string | null;
  is_active: boolean;
  is_verified: boolean;
  mfa_enabled: boolean;
  roles: string[];
}

export interface AuthSession {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: User;
}

export interface Destination {
  id: string;
  name: string;
  country_name: string;
  city_name: string;
  category: string;
  best_season: string;
  description: string;
  average_daily_budget: number;
  rating: number;
  popularity_score: number;
  is_featured: boolean;
  is_sandbox: boolean;
}

export interface Hotel {
  id: string;
  organization_id: string;
  name: string;
  city: string;
  country: string;
  star_rating: number;
  guest_rating: number;
  description: string;
  amenities: string[];
  cancellation_policy: string;
  is_sandbox: boolean;
}

export interface Flight {
  id: string;
  airline_id: string;
  flight_number: string;
  origin_code: string;
  origin_city: string;
  destination_code: string;
  destination_city: string;
  departure_at: string;
  arrival_at: string;
  duration_minutes: number;
  cabin_class: string;
  fare_price: number;
  seats_total: number;
  seats_available: number;
  status: string;
  is_sandbox: boolean;
}

export interface TourPackage {
  id: string;
  title: string;
  code: string;
  category: string;
  scope: string;
  duration_days: number;
  base_price: number;
  cost_per_guest: number;
  discount_percent: number;
  max_capacity: number;
  rating: number;
  inclusions: string[];
  highlights: string[];
  description: string;
  is_sandbox: boolean;
}

export interface BookingItem {
  id: string;
  service_type: string;
  service_id: string;
  title: string;
  quantity: number;
  unit_price: number;
  total_price: number;
  start_date?: string | null;
  end_date?: string | null;
  is_sandbox: boolean;
}

export interface Booking {
  id: string;
  reference_code: string;
  booking_type: string;
  status: string;
  currency: string;
  subtotal: number;
  tax_amount: number;
  discount_amount: number;
  total_amount: number;
  paid_amount: number;
  cancellation_fee: number;
  refunded_amount: number;
  travel_start_date?: string | null;
  travel_end_date?: string | null;
  notes?: string | null;
  is_sandbox: boolean;
  items: BookingItem[];
  created_at: string;
}

export interface ItineraryItem {
  id: string;
  title: string;
  category: string;
  location: string;
  start_time: string;
  end_time: string;
  estimated_cost: number;
  sequence_order: number;
}

export interface ItineraryDay {
  id: string;
  day_number: number;
  plan_date: string;
  city: string;
  items: ItineraryItem[];
}

export interface Itinerary {
  id: string;
  title: string;
  destinations_csv: string;
  start_date: string;
  end_date: string;
  budget_limit: number;
  estimated_cost: number;
  travelers_count: number;
  share_token?: string | null;
  is_public: boolean;
  days: ItineraryDay[];
}

export interface Customer {
  id: string;
  full_name: string;
  email: string;
  phone?: string | null;
  country?: string | null;
  segment: string;
  total_bookings: number;
  total_spend: number;
  cancellation_count: number;
  satisfaction_score: number;
}
