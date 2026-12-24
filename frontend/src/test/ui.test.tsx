import React from 'react';
import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { KpiCard, PageHeader, SandboxTag, StatusBadge } from '../components/ui';

describe('TravelSphere UI Design System', () => {
  it('renders StatusBadge with normalized text', () => {
    render(<StatusBadge status="payment_pending" />);
    expect(screen.getByText('payment pending')).toBeInTheDocument();
  });

  it('renders KpiCard with label and numeric value', () => {
    render(<KpiCard label="Net Revenue" value="$124,500" subtext="Last 30 days" />);
    expect(screen.getByText('Net Revenue')).toBeInTheDocument();
    expect(screen.getByText('$124,500')).toBeInTheDocument();
    expect(screen.getByText('Last 30 days')).toBeInTheDocument();
  });

  it('renders PageHeader and SandboxTag', () => {
    render(
      <div>
        <PageHeader title="Executive Dashboard" subtitle="Live metrics" />
        <SandboxTag />
      </div>
    );
    expect(screen.getByText('Executive Dashboard')).toBeInTheDocument();
    expect(screen.getByText('Sandbox Data')).toBeInTheDocument();
  });
});
