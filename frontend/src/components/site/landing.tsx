'use client';

import Link from 'next/link';
import { DECISIONS, PROBLEMS, TRUST } from '@/content/site';
import { SOLUTIONS } from '@/content/solutions';
import { useText } from '@/hooks/use-text';
import { productById } from '@/lib/registry';
import { EvidenceBridge } from './evidence-bridge';
import { ProductTable } from './product-table';
import { Container, PrimaryLink, Section, TextLink } from './ui';

export function Landing() {
  const text = useText();
  return (
    <>
      <Container className="pb-20 pt-14 sm:pb-24 sm:pt-20">
        <h1 className="max-w-5xl font-display text-[clamp(2.6rem,8vw,6rem)] font-semibold leading-[0.98] tracking-[-0.035em]">
          {text({ en: 'Opportunity meets capability.', fr: 'L’opportunité rencontre la compétence.' })}
        </h1>
        <div className="mt-8 grid gap-8 lg:grid-cols-[1.2fr_1fr] lg:items-end">
          <p className="max-w-xl text-lg leading-relaxed text-site-muted sm:text-xl">
            {text({
              en: 'AIROS helps people show what they can do, and helps employers decide on evidence. It is still being built, so every product here shows its real status.',
              fr: 'AIROS aide chacun à montrer ce qu’il sait faire, et les employeurs à décider sur des preuves. Il est encore en construction : chaque produit affiche ici son vrai statut.',
            })}
          </p>
          <div className="flex flex-wrap items-center gap-x-6 gap-y-3 lg:justify-end">
            <PrimaryLink href="/solutions/professionals">{text({ en: 'Find opportunities', fr: 'Trouver une opportunité' })}</PrimaryLink>
            <TextLink href="/solutions/employers">{text({ en: 'Hire talent', fr: 'Recruter' })}</TextLink>
            <TextLink href="/products/assess">{text({ en: 'Explore assessments', fr: 'Voir les évaluations' })}</TextLink>
          </div>
        </div>
        <div className="mt-14 sm:mt-16">
          <EvidenceBridge />
        </div>
      </Container>

      <Section
        tone="panel"
        title={text({ en: 'The world of work is changing. Recruitment must evolve with it.', fr: 'Le monde du travail change. Le recrutement doit évoluer avec lui.' })}
        intro={text({
          en: 'These are the problems we chose to work on, and what we think should replace them.',
          fr: 'Voici les problèmes que nous avons choisis, et ce qui devrait selon nous les remplacer.',
        })}
      >
        <ul className="border-t border-site-line">
          {PROBLEMS.map((item) => (
            <li key={item.problem.en} className="grid gap-x-10 gap-y-1 border-b border-site-line py-5 md:grid-cols-[1fr_1fr_9rem] md:items-baseline">
              <span className="text-site-muted">{text(item.problem)}</span>
              <span className="font-display text-xl font-semibold leading-snug">{text(item.answer)}</span>
              <Link href={`/products/${item.product}`} className="inline-flex min-h-9 items-center text-sm font-semibold text-site-accent underline-offset-4 hover:underline md:justify-end">
                {productById(item.product)?.name}
              </Link>
            </li>
          ))}
        </ul>
      </Section>

      <Section title={text({ en: 'Start from what you need', fr: 'Partez de votre besoin' })}>
        <ul className="grid gap-x-16 gap-y-14 md:grid-cols-2">
          {SOLUTIONS.map((solution, index) => (
            <li key={solution.slug} className={index % 2 ? 'md:mt-16' : ''}>
              <p className="font-semibold text-site-accent">{text(solution.name)}</p>
              <h3 className="mt-2 font-display text-2xl font-semibold leading-tight tracking-tight sm:text-3xl">{text(solution.title)}</h3>
              <p className="mt-3 max-w-md leading-relaxed text-site-muted">{text(solution.lead)}</p>
              <div className="mt-3">
                <TextLink href={`/solutions/${solution.slug}`}>{text({ en: 'See how', fr: 'Voir comment' })}</TextLink>
              </div>
            </li>
          ))}
        </ul>
      </Section>

      <section className="bg-airos-navy py-20 text-white dark:bg-site-panel sm:py-28">
        <Container>
          <h2 className="max-w-3xl font-display text-3xl font-semibold leading-tight tracking-tight sm:text-5xl">
            {text({ en: 'A person decides. Always.', fr: 'Une personne décide. Toujours.' })}
          </h2>
          <dl className="mt-12 border-t border-white/25">
            {DECISIONS.map((item) => (
              <div key={item.actor.en} className="grid gap-x-10 gap-y-2 border-b border-white/25 py-6 md:grid-cols-[14rem_1fr_1fr]">
                <dt className="font-display text-xl font-semibold">{text(item.actor)}</dt>
                <dd className="leading-relaxed">{text(item.does)}</dd>
                <dd className="leading-relaxed text-white/75">{text(item.never)}</dd>
              </div>
            ))}
          </dl>
        </Container>
      </section>

      <Section
        id="products"
        title={text({ en: 'Twelve products, one record of evidence', fr: 'Douze produits, un même dossier de preuves' })}
        intro={text({
          en: 'None is open to customers today. “In development” means the code runs for us. It does not mean you should rely on it.',
          fr: 'Aucun n’est ouvert aux clients aujourd’hui. « En développement » veut dire que le code tourne chez nous, pas que vous pouvez compter dessus.',
        })}
      >
        <ProductTable />
      </Section>

      <Section tone="panel" title={text({ en: 'What you can hold us to', fr: 'Ce sur quoi vous pouvez nous juger' })}>
        <div className="grid gap-x-16 gap-y-10 md:grid-cols-2">
          {TRUST.slice(0, 2).map((item) => (
            <div key={item.title.en}>
              <h3 className="font-display text-xl font-semibold">{text(item.title)}</h3>
              <p className="mt-2 leading-relaxed">{text(item.now)}</p>
              {item.open && <p className="mt-3 leading-relaxed text-site-muted">{text(item.open)}</p>}
            </div>
          ))}
        </div>
        <div className="mt-10">
          <TextLink href="/trust-center">{text({ en: 'Read what is done and what is missing', fr: 'Lire ce qui est fait et ce qui manque' })}</TextLink>
        </div>
      </Section>

      <Section
        title={text({ en: 'Help us test this on a real hiring problem', fr: 'Aidez-nous à tester sur un vrai besoin' })}
        intro={text({
          en: 'We are looking for a few employers and institutions to shape the first pilot. Tell us what is slow or unfair in how you hire today.',
          fr: 'Nous cherchons quelques employeurs et établissements pour construire le premier pilote. Dites-nous ce qui est lent ou injuste dans vos recrutements.',
        })}
      >
        <div className="flex flex-wrap items-center gap-6">
          <PrimaryLink href="/contact?intent=pilot">{text({ en: 'Ask for a pilot', fr: 'Demander un pilote' })}</PrimaryLink>
          <TextLink href="/register">{text({ en: 'Create a private account', fr: 'Créer un compte privé' })}</TextLink>
        </div>
      </Section>
    </>
  );
}
