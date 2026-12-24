import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { Badge, EmptyState, KpiCard, PageHeader, SentimentBadge, SyntheticDataBanner } from '../components/ui';

describe('UI design system components', () => {
  it('renders PageHeader with title and subtitle', () => {
    render(<PageHeader title="Executive Dashboard" subtitle="Live workspace metrics" />);
    expect(screen.getByText('Executive Dashboard')).toBeInTheDocument();
    expect(screen.getByText('Live workspace metrics')).toBeInTheDocument();
  });

  it('renders KpiCard values and hints', () => {
    render(<KpiCard label="Total Records" value={1250} hint="4 sources" tone="positive" />);
    expect(screen.getByText('Total Records')).toBeInTheDocument();
    expect(screen.getByText('1250')).toBeInTheDocument();
    expect(screen.getByText('4 sources')).toBeInTheDocument();
  });

  it('renders SentimentBadge variants accurately', () => {
    const { rerender } = render(<SentimentBadge label="positive" />);
    expect(screen.getByText('Positive')).toBeInTheDocument();
    rerender(<SentimentBadge label="negative" />);
    expect(screen.getByText('Negative')).toBeInTheDocument();
    rerender(<SentimentBadge label="neutral" />);
    expect(screen.getByText('Neutral')).toBeInTheDocument();
    rerender(<SentimentBadge label={null} />);
    expect(screen.getByText('Unanalyzed')).toBeInTheDocument();
  });

  it('renders SyntheticDataBanner notice with count', () => {
    render(<SyntheticDataBanner count={25} />);
    expect(screen.getByText(/Sample Data Notice/i)).toBeInTheDocument();
    expect(screen.getByText('25')).toBeInTheDocument();
    expect(screen.getByText(/synthetic/i)).toBeInTheDocument();
  });

  it('renders EmptyState and Badge', () => {
    render(
      <div>
        <Badge variant="indigo">#WinterPulse26</Badge>
        <EmptyState title="No records" description="Upload a CSV dataset." />
      </div>
    );
    expect(screen.getByText('#WinterPulse26')).toBeInTheDocument();
    expect(screen.getByText('No records')).toBeInTheDocument();
  });
});
