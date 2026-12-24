import React from 'react';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { describe, expect, it, vi } from 'vitest';
import { AuthProvider } from '../context/AuthContext';
import { TravellerHomePage } from '../pages/traveller/TravellerHomePage';

describe('TravellerHomePage', () => {
  it('renders discovery hero and search box', () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify([]), { status: 200, headers: { 'Content-Type': 'application/json' } })
    );
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <AuthProvider>
          <MemoryRouter>
            <TravellerHomePage />
          </MemoryRouter>
        </AuthProvider>
      </QueryClientProvider>
    );
    expect(screen.getByText(/Plan, book, and manage every journey in one platform/i)).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/Search destinations or cities/i)).toBeInTheDocument();
  });
});
