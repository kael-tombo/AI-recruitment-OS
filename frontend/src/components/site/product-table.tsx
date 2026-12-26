'use client';

import Link from 'next/link';
import { useText } from '@/hooks/use-text';
import { GROUPS } from '@/lib/registry';
import { Status } from './status';

/** Every product with its real status. */
export function ProductTable({ heading: Heading = 'h3' }: { heading?: 'h2' | 'h3' }) {
  const text = useText();
  return (
    <div className="space-y-12">
      {GROUPS.map((group) => (
        <section key={group.id} className="grid gap-4 lg:grid-cols-[16rem_1fr]">
          <Heading className="font-display text-xl font-semibold leading-snug">{text(group.name)}</Heading>
          <ul className="border-t border-site-line">
            {group.products.map((product) => (
              <li key={product.id} className="border-b border-site-line">
                <Link
                  href={`/products/${product.id}`}
                  className="group grid gap-x-6 gap-y-1 py-4 focus-visible:outline focus-visible:outline-2 focus-visible:outline-site-accent sm:grid-cols-[10rem_1fr_9rem] sm:items-baseline"
                >
                  <span className="font-semibold group-hover:text-site-accent group-hover:underline group-hover:underline-offset-4">{product.name}</span>
                  <span className="text-site-muted">{text(product.summary)}</span>
                  <Status value={product.status} />
                </Link>
              </li>
            ))}
          </ul>
        </section>
      ))}
    </div>
  );
}
