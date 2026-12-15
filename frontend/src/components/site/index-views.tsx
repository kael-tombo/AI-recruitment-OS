'use client';

import { SOLUTIONS } from '@/content/solutions';
import { useText } from '@/hooks/use-text';
import { ProductTable } from './product-table';
import { Container, PageIntro, PrimaryLink, TextLink } from './ui';

export function ProductsIndex() {
  const text = useText();
  return (
    <>
      <PageIntro
        title={text({ en: 'Products and their real status', fr: 'Les produits et leur vrai statut' })}
        lead={text({ en: 'No product is open to customers yet. This list changes when the software does.', fr: 'Aucun produit n’est encore ouvert aux clients. Cette liste change quand le logiciel change.' })}
      />
      <Container className="pb-24">
        <ProductTable heading="h2" />
      </Container>
    </>
  );
}

export function SolutionsIndex() {
  const text = useText();
  return (
    <>
      <PageIntro title={text({ en: 'Start from what you need', fr: 'Partez de votre besoin' })} lead={text({ en: 'Choose the description closest to you.', fr: 'Choisissez la description la plus proche de vous.' })} />
      <Container className="pb-24">
        <ul className="border-t border-site-line">
          {SOLUTIONS.map((solution) => (
            <li key={solution.slug} className="grid gap-x-10 gap-y-2 border-b border-site-line py-8 md:grid-cols-[1fr_1.2fr]">
              <h2 className="font-display text-2xl font-semibold leading-tight">{text(solution.name)}</h2>
              <div>
                <p className="leading-relaxed text-site-muted">{text(solution.lead)}</p>
                <TextLink href={`/solutions/${solution.slug}`}>{text(solution.title)}</TextLink>
              </div>
            </li>
          ))}
        </ul>
      </Container>
    </>
  );
}

export function PricingView() {
  const text = useText();
  const rows = [
    {
      who: text({ en: 'Professionals', fr: 'Professionnels' }),
      what: text({ en: 'A private account is free. No card is asked for.', fr: 'Le compte privé est gratuit. Aucune carte n’est demandée.' }),
      action: <TextLink href="/register">{text({ en: 'Create an account', fr: 'Créer un compte' })}</TextLink>,
    },
    {
      who: text({ en: 'Employers and institutions', fr: 'Employeurs et établissements' }),
      what: text({ en: 'Pilot terms are agreed in writing before any work starts.', fr: 'Les conditions du pilote sont fixées par écrit avant tout travail.' }),
      action: <TextLink href="/contact?intent=pilot">{text({ en: 'Ask for a pilot', fr: 'Demander un pilote' })}</TextLink>,
    },
  ];
  return (
    <>
      <PageIntro
        title={text({ en: 'There is no price list yet.', fr: 'Il n’y a pas encore de tarifs.' })}
        lead={text({
          en: 'Nothing is for sale today, so we have not published prices that we would have to change. We will set them with the first pilot customers.',
          fr: 'Rien n’est en vente aujourd’hui : nous ne publions pas de prix que nous devrions changer. Nous les fixerons avec les premiers clients pilotes.',
        })}
      />
      <Container className="pb-24">
        <dl className="border-t border-site-line">
          {rows.map((row) => (
            <div key={row.who} className="grid gap-x-10 gap-y-2 border-b border-site-line py-7 md:grid-cols-[1fr_1.4fr_12rem] md:items-baseline">
              <dt className="font-display text-2xl font-semibold">{row.who}</dt>
              <dd className="text-lg leading-relaxed text-site-muted">{row.what}</dd>
              <dd>{row.action}</dd>
            </div>
          ))}
        </dl>
      </Container>
    </>
  );
}

export function AboutView() {
  const text = useText();
  return (
    <>
      <PageIntro
        title={text({ en: 'Two sides stopped trusting each other.', fr: 'Deux camps ne se font plus confiance.' })}
        lead={text({
          en: 'Candidates feel filtered by machines. Employers feel buried in text written by machines. AIROS is our attempt to put evidence back between them.',
          fr: 'Les candidats se sentent filtrés par des machines. Les employeurs se noient dans des textes écrits par des machines. AIROS tente de remettre la preuve entre les deux.',
        })}
      />
      <Container className="pb-24">
        <div className="grid gap-x-16 gap-y-10 border-t border-site-line pt-10 md:grid-cols-[1fr_1.4fr]">
          <h2 className="font-display text-2xl font-semibold leading-tight">{text({ en: 'Where we are', fr: 'Où nous en sommes' })}</h2>
          <div className="max-w-2xl space-y-5 text-lg leading-relaxed">
            <p>{text({ en: 'AIROS is a product by Jabady. It is early. It has no customers, no awards and no success figures to show you.', fr: 'AIROS est un produit de Jabady. Il est jeune. Il n’a ni clients, ni prix, ni chiffres de réussite à vous montrer.' })}</p>
            <p>
              {text({
                en: 'Resume review works in development. AI reads a document with your permission and shows the sentence behind each claim. You decide what stays.',
                fr: 'La revue de CV fonctionne en développement. Une IA lit un document avec votre accord et montre la phrase derrière chaque acquis. Vous décidez de ce qui reste.',
              })}
            </p>
            <p>
              {text({
                en: 'The problems we describe come from our own research. We still need to check them with the people who live them.',
                fr: 'Les problèmes décrits viennent de nos propres recherches. Il nous reste à les vérifier auprès des personnes concernées.',
              })}
            </p>
            <div className="flex flex-wrap items-center gap-6 pt-3">
              <PrimaryLink href="/contact">{text({ en: 'Talk to us', fr: 'Nous parler' })}</PrimaryLink>
              <TextLink href="/products">{text({ en: 'See every product status', fr: 'Voir le statut des produits' })}</TextLink>
            </div>
          </div>
        </div>
      </Container>
    </>
  );
}
