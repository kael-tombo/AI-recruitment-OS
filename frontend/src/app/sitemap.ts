import type { MetadataRoute } from 'next';
import { SOLUTIONS } from '@/content/solutions';
import { PRODUCTS } from '@/lib/registry';

/** Public pages only. Signed-in pages and the offline page do not belong here. */
export default function sitemap(): MetadataRoute.Sitemap {
  return [
    '',
    '/products',
    ...PRODUCTS.map((product) => `/products/${product.id}`),
    '/solutions',
    ...SOLUTIONS.map((solution) => `/solutions/${solution.slug}`),
    '/trust-center',
    '/pricing',
    '/about',
    '/contact',
  ].map((path) => ({ url: `https://airos.io${path}` }));
}
