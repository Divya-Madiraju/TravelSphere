import React, { useState } from 'react';
import { useMutation, useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { Star } from 'lucide-react';
import { apiRequest } from '../../api/client';
import type { Hotel } from '../../types';
import { useAuth } from '../../context/AuthContext';
import { EmptyState, ErrorBanner, LoadingState, Modal, PageHeader, SandboxTag } from '../../components/ui';

interface AvailRoom {
  room_id: string;
  room_number: string;
  category_name: string;
  max_occupancy: number;
  nights: number;
  total_price: number;
  avg_nightly_rate: number;
  is_sandbox: boolean;
}

export function HotelsPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [city, setCity] = useState('');
  const [selected, setSelected] = useState<Hotel | null>(null);
  const today = new Date();
  const [checkIn, setCheckIn] = useState(new Date(today.getTime() + 7 * 86400000).toISOString().slice(0, 10));
  const [checkOut, setCheckOut] = useState(new Date(today.getTime() + 10 * 86400000).toISOString().slice(0, 10));
  const [msg, setMsg] = useState('');

  const { data: hotels = [], isLoading } = useQuery({
    queryKey: ['hotels-list', city],
    queryFn: () => apiRequest<Hotel[]>(`/hotels${city ? `?city=${encodeURIComponent(city)}` : ''}`),
  });

  const { data: availability, isFetching: checking } = useQuery({
    queryKey: ['hotel-avail', selected?.id, checkIn, checkOut],
    queryFn: () => apiRequest<{ available_count: number; rooms: AvailRoom[] }>(`/hotels/${selected!.id}/availability?check_in=${checkIn}&check_out=${checkOut}`),
    enabled: Boolean(selected && checkIn && checkOut && checkOut > checkIn),
  });

  const bookMut = useMutation({
    mutationFn: (room: AvailRoom) =>
      apiRequest('/bookings', {
        method: 'POST',
        body: JSON.stringify({
          booking_type: 'individual',
          travel_start_date: checkIn,
          travel_end_date: checkOut,
          is_sandbox: true,
          items: [{
            service_type: 'hotel',
            service_id: room.room_id,
            title: `${selected!.name} — ${room.category_name} (Room ${room.room_number})`,
            quantity: 1,
            unit_price: room.total_price,
            start_date: checkIn,
            end_date: checkOut,
            is_sandbox: true,
          }],
          passengers: [{ full_name: user?.full_name || 'Guest Traveller', email: user?.email }],
        }),
      }),
    onSuccess: () => {
      setSelected(null);
      navigate('/bookings');
    },
    onError: (err) => setMsg(err instanceof Error ? err.message : 'Booking failed'),
  });

  return (
    <div>
      <PageHeader title="Hotels & Accommodations" subtitle="Live date-range availability, seasonal rate calculations, and instant sandbox reservation." />
      <div className="ts-card p-4 mb-6 flex flex-col sm:flex-row gap-3">
        <input className="ts-input sm:max-w-xs" placeholder="Filter by city…" value={city} onChange={(e) => setCity(e.target.value)} />
        <div>
          <label className="ts-label">Check-in</label>
          <input type="date" className="ts-input" value={checkIn} onChange={(e) => setCheckIn(e.target.value)} />
        </div>
        <div>
          <label className="ts-label">Check-out</label>
          <input type="date" className="ts-input" value={checkOut} onChange={(e) => setCheckOut(e.target.value)} />
        </div>
      </div>

      {isLoading ? (
        <LoadingState />
      ) : hotels.length === 0 ? (
        <EmptyState title="No hotels found" description="Try another city filter." />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {hotels.map((h) => (
            <div key={h.id} className="ts-card p-5 flex flex-col justify-between gap-4">
              <div>
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-amber-600 inline-flex items-center gap-1">
                    <Star className="h-3.5 w-3.5 fill-amber-400" /> {h.star_rating}-Star · {h.guest_rating}
                  </span>
                  <SandboxTag show={h.is_sandbox} />
                </div>
                <h3 className="mt-2 text-lg font-semibold text-slate-900">{h.name}</h3>
                <p className="text-xs text-slate-500">{h.city}, {h.country}</p>
                <p className="mt-2 text-xs text-slate-600">{h.description}</p>
                <div className="mt-3 flex flex-wrap gap-1.5">
                  {h.amenities.slice(0, 4).map((a) => (
                    <span key={a} className="rounded bg-slate-100 px-2 py-0.5 text-[11px] text-slate-600">{a}</span>
                  ))}
                </div>
              </div>
              <button className="ts-btn-primary w-full" onClick={() => { setMsg(''); setSelected(h); }}>
                Check Availability & Book
              </button>
            </div>
          ))}
        </div>
      )}

      <Modal open={Boolean(selected)} title={selected ? `Available Rooms — ${selected.name}` : ''} onClose={() => setSelected(null)}>
        <div className="space-y-4">
          {msg && <ErrorBanner message={msg} />}
          {checking ? (
            <LoadingState message="Checking live room availability…" />
          ) : !availability || availability.rooms.length === 0 ? (
            <p className="text-sm text-slate-500">No rooms available for {checkIn} to {checkOut}.</p>
          ) : (
            availability.rooms.map((rm) => (
              <div key={rm.room_id} className="border border-slate-200 rounded-lg p-3.5 flex items-center justify-between gap-3">
                <div>
                  <p className="text-sm font-semibold text-slate-900">{rm.category_name} · Room {rm.room_number}</p>
                  <p className="text-xs text-slate-500">Up to {rm.max_occupancy} guests · ${rm.avg_nightly_rate}/night × {rm.nights} nights</p>
                </div>
                <div className="text-right">
                  <p className="text-base font-semibold text-navy-900 tabular-nums">${rm.total_price}</p>
                  <button
                    className="ts-btn-accent !py-1 !px-3 !text-xs mt-1"
                    disabled={bookMut.isPending}
                    onClick={() => {
                      if (!user) { navigate('/login'); return; }
                      bookMut.mutate(rm);
                    }}
                  >
                    {user ? 'Book Now' : 'Sign in to book'}
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      </Modal>
    </div>
  );
}
