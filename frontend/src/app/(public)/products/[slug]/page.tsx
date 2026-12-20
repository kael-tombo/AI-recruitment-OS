import type { Metadata } from 'next';
import { ProductView } from '@/components/site/product-view';
import { PRODUCTS, productById } from '@/lib/registry';

type Props = { params: Promise<{ slug: string }> };

export const dynamicParams = false;
export const generateStaticParams = () => PRODUCTS.map((product) => ({ slug: product.id }));

export async function generateMetadata(props: Props): Promise<Metadata> {
  const { slug } = await props.params;
  const product = productById(slug);
  return product ? { title: product.name.replace(/^AIROS /, ''), description: product.summary.en } : {};
}

export default async function ProductPage(props: Props) {
  const { slug } = await props.params;
  return <ProductView id={slug} />;
}
