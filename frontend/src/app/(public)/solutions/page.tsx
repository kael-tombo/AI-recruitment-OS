import type { Metadata } from 'next';
import { SolutionsIndex } from '@/components/site/index-views';

export const metadata: Metadata = {
  title: 'Solutions',
  description: 'AIROS for professionals, employers, enterprises and institutions.',
};

export default function Page() {
  return <SolutionsIndex />;
}
