import type { Metadata } from 'next';
import { DecisionLetterView } from '@/components/site/decision-letter';

export const metadata: Metadata = {
  title: 'A decision about you',
  robots: { index: false, follow: false },
  referrer: 'no-referrer',
};

export default function DecisionPage() {
  return <DecisionLetterView />;
}
