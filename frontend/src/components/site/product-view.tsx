'use client';

import Link from 'next/link';
import { PRODUCT_COPY } from '@/content/products';
import { useText } from '@/hooks/use-text';
import { GROUPS, productById } from '@/lib/registry';
import { ProductIcon } from './product-icon';
import { Status } from './status';
import { Container, PageIntro, PrimaryLink, Section, TextLink } from './ui';

export function ProductView({ id }: { id: string }) {
  const text = useText();
  const product = productById(id)!;
  const copy = PRODUCT_COPY[id];
  const group = GROUPS.find((item) => item.id === product.group)!;
  // Resume review is the only thing a visitor can open an account for.
  const canTry = id === 'career';

  return (
    <>
      <PageIntro title={text(product.summary)} lead={text(copy.problem)}>
        <p className="flex flex-wrap items-center gap-x-5 gap-y-2">
          <span className="inline-flex items-center gap-2 font-semibold">
            <ProductIcon id={id} className="h-5 w-5 text-site-accent" />
            {product.name}
          </span>
          <Status value={product.status} />
          <span className="text-sm text-site-muted">{text(group.name)}</span>
        </p>
      </PageIntro>

      <Container className="pb-20">
        <dl className="grid gap-x-16 gap-y-6 border-t border-site-line pt-8 md:grid-cols-2">
          <div>
            <dt className="text-sm font-semibold text-site-muted">{text({ en: 'Who it is for', fr: 'Pour qui' })}</dt>
            <dd className="mt-1 text-lg">{text(copy.audience)}</dd>
          </div>
          {product.note && (
            <div>
              <dt className="text-sm font-semibold text-site-muted">{text({ en: 'Where it stands', fr: 'Où en est-on' })}</dt>
              <dd className="mt-1 text-lg">{text(product.note)}</dd>
            </div>
          )}
        </dl>
      </Container>

      <Section
        tone="panel"
        title={canTry ? text({ en: 'How it works', fr: 'Comment ça marche' }) : text({ en: 'How it is meant to work', fr: 'Comment cela doit fonctionner' })}
      >
        <ol className="max-w-3xl border-l-2 border-site-accent">
          {copy.steps.map((step) => (
            <li key={step.en} className="relative py-4 pl-8 font-display text-xl leading-snug sm:text-2xl">
              <span className="absolute -left-[7px] top-[1.65rem] h-3 w-3 rounded-full border-2 border-site-accent bg-site-panel" aria-hidden="true" />
              {text(step)}
            </li>
          ))}
        </ol>
        <p className="mt-10 max-w-2xl text-lg leading-relaxed">{text(copy.limit)}</p>
      </Section>

      <Section title={text({ en: 'What exists today', fr: 'Ce qui existe aujourd’hui' })}>
        <ul className="max-w-3xl border-t border-site-line">
          {product.features.map((feature) => (
            <li key={feature.id} className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1 border-b border-site-line py-4">
              <span>
                <span className="font-semibold">{text(feature.name)}</span>
                {feature.brain && <span className="ml-3 text-sm text-site-muted">{text({ en: 'uses AI', fr: 'utilise l’IA' })}</span>}
              </span>
              <Status value={feature.status} />
            </li>
          ))}
        </ul>
        <div className="mt-12 flex flex-wrap items-center gap-x-8 gap-y-4">
          {canTry ? (
            <PrimaryLink href="/register">{text({ en: 'Create a private account', fr: 'Créer un compte privé' })}</PrimaryLink>
          ) : (
            <PrimaryLink href="/contact?intent=product">{text({ en: 'Tell us what you need', fr: 'Dites-nous votre besoin' })}</PrimaryLink>
          )}
          <TextLink href="/trust-center">{text({ en: 'How we handle data', fr: 'Comment nous traitons les données' })}</TextLink>
        </div>
        <p className="mt-14 text-site-muted">
          {text({ en: 'Meant to work with', fr: 'Prévu pour fonctionner avec' })}{' '}
          {product.related.map((related, index) => (
            <span key={related}>
              {index > 0 && ', '}
              <Link href={`/products/${related}`} className="font-semibold text-site-accent underline-offset-4 hover:underline">
                {productById(related)?.name}
              </Link>
            </span>
          ))}
        </p>
      </Section>
    </>
  );
}
