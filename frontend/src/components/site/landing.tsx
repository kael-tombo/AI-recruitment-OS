'use client';

import Image from 'next/image';
import Link from 'next/link';
import { DECISIONS, PROBLEMS, TRUST } from '@/content/site';
import { useText } from '@/hooks/use-text';
import { productById } from '@/lib/registry';
import { ProductTable } from './product-table';
import { ResumeStory } from './resume-story';
import { Container, PrimaryLink, TextLink } from './ui';

const HUGE = 'text-balance text-[clamp(2.4rem,6.4vw,6rem)] font-semibold leading-[0.97] tracking-[-0.035em]';
const LARGE = 'text-balance text-[clamp(2rem,4.2vw,3.75rem)] font-semibold leading-[1.02] tracking-[-0.03em]';

export function Landing() {
  const text = useText();
  return (
    <>
      <ResumeStory />

      <section className="py-24 sm:py-36">
        <Container>
          <h2 className={HUGE}>{text({ en: 'A polished application now takes a minute to write.', fr: 'Une belle candidature s’écrit désormais en une minute.' })}</h2>
          <p className="mt-6 max-w-xl text-lg leading-relaxed text-site-muted sm:text-xl">
            {text({ en: 'So it says little about the person. These are the problems we chose to work on, and our answer to each.', fr: 'Elle en dit donc peu sur la personne. Voici les problèmes que nous avons choisis, et notre réponse à chacun.' })}
          </p>
          <ul className="mt-16 border-t border-site-line">
            {PROBLEMS.map((item) => (
              <li key={item.problem.en} className="grid gap-x-10 gap-y-1 border-b border-site-line py-6 md:grid-cols-[1fr_1.2fr_9rem] md:items-baseline">
                <span className="text-site-muted">{text(item.problem)}</span>
                <span className="text-xl font-semibold leading-snug sm:text-2xl">{text(item.answer)}</span>
                <Link href={`/products/${item.product}`} className="inline-flex min-h-11 items-center font-semibold text-site-accent underline-offset-4 hover:underline md:justify-end">
                  {productById(item.product)?.name}
                </Link>
              </li>
            ))}
          </ul>
        </Container>
      </section>

      <section className="overflow-x-clip bg-site-panel py-24 sm:py-32">
        <Container>
          <div className="grid gap-x-16 gap-y-6 lg:grid-cols-[1.3fr_1fr] lg:items-end">
            <h2 className={LARGE}>{text({ en: 'The review desk, as it runs today', fr: 'La revue, telle qu’elle fonctionne aujourd’hui' })}</h2>
            <p className="text-lg leading-relaxed text-site-muted">
              {text({
                en: 'Each thing the job needs has a thread. It is solid when someone wrote down what they saw, and broken when nobody did.',
                fr: 'Chaque besoin du poste a son fil. Il est plein quand quelqu’un a noté ce qu’il a vu, et brisé quand personne ne l’a fait.',
              })}
            </p>
          </div>
        </Container>
        <figure className="mx-auto mt-14 max-w-[84rem] px-5 sm:px-8">
          <Image
            src={text({ en: '/site/review-en.png', fr: '/site/review-fr.png' })}
            width={2880}
            height={1800}
            sizes="(min-width: 1344px) 1280px, 100vw"
            alt={text({
              en: 'Review screen for a test candidate. Two of three job needs have written evidence, one has none, and the decision form asks for a reason.',
              fr: 'Écran de revue d’une candidature de test. Deux besoins sur trois ont une preuve écrite, un n’en a pas, et le formulaire de décision demande une raison.',
            })}
            className="h-auto w-full rounded-lg border border-site-line"
          />
          <figcaption className="mt-4 text-site-muted">{text({ en: 'A real screen with test data. No customer uses it yet.', fr: 'Un vrai écran avec des données de test. Aucun client ne l’utilise encore.' })}</figcaption>
        </figure>
      </section>

      <section className="dark bg-site-page py-24 text-site-text sm:py-36">
        <Container>
          <h2 className={HUGE}>{text({ en: 'No model decides about a person.', fr: 'Aucun modèle ne décide du sort d’une personne.' })}</h2>
          <dl className="mt-16 border-t border-site-line">
            {DECISIONS.map((item) => (
              <div key={item.actor.en} className="grid gap-x-10 gap-y-2 border-b border-site-line py-7 md:grid-cols-[16rem_1fr_1fr]">
                <dt className="text-2xl font-semibold">{text(item.actor)}</dt>
                <dd className="text-lg leading-relaxed">{text(item.does)}</dd>
                <dd className="text-lg leading-relaxed text-site-muted">{text(item.never)}</dd>
              </div>
            ))}
          </dl>
        </Container>
      </section>

      <section id="products" className="scroll-mt-20 py-24 sm:py-36">
        <Container>
          <div className="grid gap-x-16 gap-y-6 lg:grid-cols-[1.3fr_1fr] lg:items-end">
            <h2 className={LARGE}>{text({ en: 'Twelve products, and where each one really stands', fr: 'Douze produits, et où en est vraiment chacun' })}</h2>
            <p className="text-lg leading-relaxed text-site-muted">
              {text({
                en: 'None is open to customers. “In development” means the code runs for us. Please do not rely on it yet.',
                fr: 'Aucun n’est ouvert aux clients. « En développement » veut dire que le code tourne chez nous. Ne comptez pas encore dessus.',
              })}
            </p>
          </div>
          <div className="mt-16">
            <ProductTable />
          </div>
        </Container>
      </section>

      <section className="border-t border-site-line py-24 sm:py-32">
        <Container className="grid gap-x-20 gap-y-16 lg:grid-cols-[1.3fr_1fr]">
          <div>
            <h2 className={LARGE}>{text({ en: 'Bring us one job you find hard to fill', fr: 'Apportez-nous un poste difficile à pourvoir' })}</h2>
            <p className="mt-6 max-w-xl text-lg leading-relaxed text-site-muted sm:text-xl">
              {text({
                en: 'We are looking for a few employers and schools for the first pilot. Tell us what is slow or unfair in how you hire today.',
                fr: 'Nous cherchons quelques employeurs et établissements pour le premier pilote. Dites-nous ce qui est lent ou injuste dans vos recrutements.',
              })}
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-x-6 gap-y-3">
              <PrimaryLink href="/contact?intent=pilot">{text({ en: 'Ask for a pilot', fr: 'Demander un pilote' })}</PrimaryLink>
              <TextLink href="/register">{text({ en: 'Create a private account', fr: 'Créer un compte privé' })}</TextLink>
            </div>
          </div>
          <div>
            <h3 className="text-xl font-semibold">{text(TRUST[0].title)}</h3>
            <p className="mt-3 text-lg leading-relaxed">{text(TRUST[0].now)}</p>
            {TRUST[0].open && <p className="mt-3 text-lg leading-relaxed text-site-muted">{text(TRUST[0].open)}</p>}
            <div className="mt-4">
              <TextLink href="/trust-center">{text({ en: 'See everything that is still missing', fr: 'Voir tout ce qui manque encore' })}</TextLink>
            </div>
          </div>
        </Container>
      </section>
    </>
  );
}
