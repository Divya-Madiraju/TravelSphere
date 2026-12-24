import React from 'react';
import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { EmptyState, ErrorBanner, LoadingState, Modal } from '../components/ui';

describe('UI Feedback & Modal components', () => {
  it('renders LoadingState and ErrorBanner', () => {
    render(
      <div>
        <LoadingState message="Fetching hotels..." />
        <ErrorBanner message="Network unreachable" />
      </div>
    );
    expect(screen.getByText('Fetching hotels...')).toBeInTheDocument();
    expect(screen.getByText('Network unreachable')).toBeInTheDocument();
  });

  it('renders EmptyState with description', () => {
    render(<EmptyState title="No trips" description="Create your first itinerary" />);
    expect(screen.getByText('No trips')).toBeInTheDocument();
    expect(screen.getByText('Create your first itinerary')).toBeInTheDocument();
  });

  it('renders accessible Modal dialog when open', () => {
    render(
      <Modal open={true} title="Edit Booking" onClose={() => {}}>
        <p>Modal Body</p>
      </Modal>
    );
    expect(screen.getByRole('dialog', { name: 'Edit Booking' })).toBeInTheDocument();
    expect(screen.getByText('Modal Body')).toBeInTheDocument();
  });
});
