import type { Metadata } from 'next';
import { TrustView } from '@/components/site/trust-view';

export const metadata: Metadata = {
  title: 'Trust',
  description: 'How AIROS handles personal data, AI and hiring decisions today, and what is still missing.',
};

export default function TrustCenterPage() {
  return <TrustView />;
}
