import type { Metadata } from 'next';
import { ProductView } from '@/components/site/product-view';
import { PRODUCTS, productById } from '@/lib/registry';

type Props = { params: { slug: string } };

export const dynamicParams = false;
export const generateStaticParams = () => PRODUCTS.map((product) => ({ slug: product.id }));

export function generateMetadata({ params }: Props): Metadata {
  const product = productById(params.slug);
  return product ? { title: product.name.replace(/^AIROS /, ''), description: product.summary.en } : {};
}

export default function ProductPage({ params }: Props) {
  return <ProductView id={params.slug} />;
}
