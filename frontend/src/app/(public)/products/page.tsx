import type { Metadata } from 'next';
import { ProductsIndex } from '@/components/site/index-views';

export const metadata: Metadata = {
  title: 'Products',
  description: 'Every AIROS product with its real status.',
};

export default function Page() {
  return <ProductsIndex />;
}
