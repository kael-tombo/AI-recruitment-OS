import type { Metadata } from 'next';
import { AboutView } from '@/components/site/index-views';

export const metadata: Metadata = {
  title: 'About',
  description: 'AIROS is an early product by Jabady that puts evidence at the centre of hiring.',
};

export default function Page() {
  return <AboutView />;
}
