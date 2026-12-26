'use client';

import Link from 'next/link';
import { SOLUTIONS } from '@/content/solutions';
import { useText } from '@/hooks/use-text';
import { productById } from '@/lib/registry';
import { Status } from './status';
import { PageIntro, PrimaryLink, Section, TextLink } from './ui';

export function SolutionView({ slug }: { slug: string }) {
  const text = useText();
  const solution = SOLUTIONS.find((item) => item.slug === slug)!;
  return (
    <>
      <PageIntro title={text(solution.title)} lead={text(solution.lead)}>
        <PrimaryLink href={solution.cta.href}>{text(solution.cta.label)}</PrimaryLink>
      </PageIntro>
      <Section tone="panel" title={text({ en: 'What you want to do', fr: 'Ce que vous voulez faire' })}>
        <ul className="border-t border-site-line">
          {solution.needs.map((item) => {
            const product = productById(item.product)!;
            return (
              <li key={item.need.en} className="grid gap-x-10 gap-y-2 border-b border-site-line py-6 md:grid-cols-[1.2fr_1fr_11rem]">
                <h3 className="font-display text-xl font-semibold leading-snug">{text(item.need)}</h3>
                <p className="leading-relaxed text-site-muted">{text(item.answer)}</p>
                <div>
                  <Link href={`/products/${product.id}`} className="block font-semibold text-site-accent underline-offset-4 hover:underline">
                    {product.name}
                  </Link>
                  <Status value={product.status} className="mt-1" />
                </div>
              </li>
            );
          })}
        </ul>
        <div className="mt-10">
          <TextLink href="/trust-center">{text({ en: 'How we handle data', fr: 'Comment nous traitons les données' })}</TextLink>
        </div>
      </Section>
    </>
  );
}
