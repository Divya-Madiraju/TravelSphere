import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Compass, Hotel, MapPin, Plane, Search, Sparkles, Star } from 'lucide-react';
import { apiRequest } from '../../api/client';
import type { Destination, Hotel as HotelType, TourPackage } from '../../types';
import { useAuth } from '../../context/AuthContext';
import { SandboxTag, LoadingState } from '../../components/ui';

export function TravellerHomePage() {
  const { user } = useAuth();
  const [searchTerm, setSearchTerm] = useState('');

  const { data: destinations = [], isLoading: ld } = useQuery({
    queryKey: ['destinations', searchTerm],
    queryFn: () => apiRequest<Destination[]>(`/destinations${searchTerm ? `?q=${encodeURIComponent(searchTerm)}` : ''}`),
  });
  const { data: hotels = [] } = useQuery({
    queryKey: ['hotels-home'],
    queryFn: () => apiRequest<HotelType[]>('/hotels?limit=4'),
  });
  const { data: tours = [] } = useQuery({
    queryKey: ['tours-home'],
    queryFn: () => apiRequest<TourPackage[]>('/tours?limit=4'),
  });
  const { data: recs } = useQuery({
    queryKey: ['ml-recs', Boolean(user)],
    queryFn: () => apiRequest<{ recommendations: { id: string; name: string; type: string; recommendation_score: number; reason: string; is_sandbox: boolean }[] }>('/ml/recommendations?interests=cultural,luxury,beach&top_k=4'),
    enabled: Boolean(user),
  });

  return (
    <div className="space-y-10">
      <section className="rounded-2xl bg-navy-900 text-white p-8 sm:p-10 border border-navy-800">
        <div className="max-w-2xl">
          <p className="text-xs font-semibold uppercase tracking-widest text-teal-300 mb-2">
            Intelligent Travel Discovery
          </p>
          <h1 className="text-3xl sm:text-4xl font-semibold tracking-tight leading-tight">
            Plan, book, and manage every journey in one platform
          </h1>
          <p className="mt-3 text-sm sm:text-base text-slate-300">
            Search destinations, hotels, flights, and curated tour packages with itinerary route optimization and transparent pricing.
          </p>
          <div className="mt-6 flex flex-col sm:flex-row gap-2">
            <div className="relative flex-1">
              <Search className="h-4 w-4 text-slate-400 absolute left-3 top-3" />
              <input
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                placeholder="Search destinations or cities (e.g. Kyoto, Paris, Bali)…"
                className="w-full rounded-lg bg-white text-slate-900 pl-9 pr-3 py-2.5 text-sm placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-teal-400"
              />
            </div>
            <Link to="/hotels" className="ts-btn-accent !py-2.5 !px-5">
              <Hotel className="h-4 w-4" /> Browse Hotels
            </Link>
          </div>
          <div className="mt-4 flex flex-wrap gap-2 text-xs">
            <Link to="/flights" className="rounded-md bg-navy-800 hover:bg-navy-700 px-3 py-1.5 inline-flex items-center gap-1.5">
              <Plane className="h-3.5 w-3.5" /> Flights
            </Link>
            <Link to="/tours" className="rounded-md bg-navy-800 hover:bg-navy-700 px-3 py-1.5 inline-flex items-center gap-1.5">
              <Compass className="h-3.5 w-3.5" /> Tour Packages
            </Link>
            <Link to="/itineraries" className="rounded-md bg-navy-800 hover:bg-navy-700 px-3 py-1.5 inline-flex items-center gap-1.5">
              <MapPin className="h-3.5 w-3.5" /> Build Itinerary
            </Link>
          </div>
        </div>
      </section>

      {recs && recs.recommendations.length > 0 && (
        <section>
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-slate-900 flex items-center gap-2">
              <Sparkles className="h-5 w-5 text-tealbrand-600" /> Personalized AI Recommendations
            </h2>
            <span className="text-xs text-slate-500">TF-IDF + preference matching</span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {recs.recommendations.map((r) => (
              <div key={r.id} className="ts-card p-4 flex flex-col justify-between gap-2">
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-[11px] font-semibold uppercase text-tealbrand-700">{r.type}</span>
                    <span className="text-xs font-semibold text-navy-900 tabular-nums">{r.recommendation_score}% match</span>
                  </div>
                  <h3 className="mt-1 font-semibold text-slate-900 text-sm">{r.name}</h3>
                  <p className="mt-1 text-xs text-slate-500">{r.reason}</p>
                </div>
                <SandboxTag show={r.is_sandbox} />
              </div>
            ))}
          </div>
        </section>
      )}

      <section>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-slate-900">Featured Destinations</h2>
          <Link to="/destinations" className="text-sm font-medium text-navy-700 hover:underline">View all</Link>
        </div>
        {ld ? (
          <LoadingState />
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {destinations.slice(0, 8).map((d) => (
              <Link key={d.id} to="/destinations" className="ts-card p-4 hover:border-navy-300 transition flex flex-col justify-between gap-3">
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-medium uppercase text-slate-500">{d.category}</span>
                    <span className="inline-flex items-center gap-1 text-xs font-semibold text-amber-600 tabular-nums">
                      <Star className="h-3.5 w-3.5 fill-amber-400 text-amber-400" /> {d.rating}
                    </span>
                  </div>
                  <h3 className="mt-1 text-base font-semibold text-slate-900">{d.name}</h3>
                  <p className="text-xs text-slate-500">{d.city_name}, {d.country_name}</p>
                  <p className="mt-2 text-xs text-slate-600 line-clamp-2">{d.description}</p>
                </div>
                <div className="flex items-center justify-between pt-2 border-t border-slate-100">
                  <span className="text-xs font-semibold text-slate-800 tabular-nums">~${d.average_daily_budget}/day</span>
                  <SandboxTag show={d.is_sandbox} />
                </div>
              </Link>
            ))}
          </div>
        )}
      </section>

      <section className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div>
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-lg font-semibold text-slate-900">Top Hotels</h2>
            <Link to="/hotels" className="text-sm font-medium text-navy-700 hover:underline">Explore</Link>
          </div>
          <div className="space-y-3">
            {hotels.map((h) => (
              <Link key={h.id} to="/hotels" className="ts-card p-4 flex items-center justify-between gap-4 hover:border-navy-300 transition">
                <div>
                  <h3 className="text-sm font-semibold text-slate-900">{h.name}</h3>
                  <p className="text-xs text-slate-500">{h.city}, {h.country} · {h.star_rating}-star</p>
                </div>
                <div className="text-right space-y-1">
                  <div className="text-xs font-semibold text-amber-600">{h.guest_rating} / 5</div>
                  <SandboxTag show={h.is_sandbox} />
                </div>
              </Link>
            ))}
          </div>
        </div>
        <div>
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-lg font-semibold text-slate-900">Curated Tour Packages</h2>
            <Link to="/tours" className="text-sm font-medium text-navy-700 hover:underline">Explore</Link>
          </div>
          <div className="space-y-3">
            {tours.map((t) => (
              <Link key={t.id} to="/tours" className="ts-card p-4 flex items-center justify-between gap-4 hover:border-navy-300 transition">
                <div>
                  <h3 className="text-sm font-semibold text-slate-900">{t.title}</h3>
                  <p className="text-xs text-slate-500 capitalize">{t.category} · {t.duration_days} days</p>
                </div>
                <div className="text-right space-y-1">
                  <div className="text-sm font-semibold text-navy-900 tabular-nums">${t.base_price.toLocaleString()}</div>
                  <SandboxTag show={t.is_sandbox} />
                </div>
              </Link>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
