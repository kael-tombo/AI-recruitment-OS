import type { Metadata } from 'next';
import { PricingView } from '@/components/site/index-views';

export const metadata: Metadata = {
  title: 'Pricing',
  description: 'AIROS has no price list yet. Private accounts are free; pilot terms are agreed in writing.',
};

export default function Page() {
  return <PricingView />;
}
