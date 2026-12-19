'use client';

import { TRUST } from '@/content/site';
import { useText } from '@/hooks/use-text';
import { Container, PageIntro, PrimaryLink, TextLink } from './ui';

/** What is done and what is missing. Shown to visitors and to workspace admins alike. */
export function TrustTable() {
  const text = useText();
  return (
    <div>
      <div className="hidden gap-x-10 border-t border-site-line py-3 text-sm font-semibold text-site-muted md:grid md:grid-cols-[14rem_1fr_1fr]">
        <span />
        <span>{text({ en: 'Today', fr: 'Aujourd’hui' })}</span>
        <span>{text({ en: 'Still missing', fr: 'Ce qui manque' })}</span>
      </div>
      {TRUST.map((item) => (
        <section key={item.title.en} className="grid gap-x-10 gap-y-3 border-t border-site-line py-7 last-of-type:border-b md:grid-cols-[14rem_1fr_1fr]">
          <h2 className="font-display text-xl font-semibold leading-snug">{text(item.title)}</h2>
          <p className="leading-relaxed">{text(item.now)}</p>
          {item.open && (
            <p className="leading-relaxed text-site-muted">
              <span className="font-semibold md:hidden">{text({ en: 'Still missing: ', fr: 'Ce qui manque : ' })}</span>
              {text(item.open)}
            </p>
          )}
        </section>
      ))}
    </div>
  );
}

export function TrustView() {
  const text = useText();
  return (
    <>
      <PageIntro
        title={text({ en: 'What is done, and what is missing.', fr: 'Ce qui est fait, et ce qui manque.' })}
        lead={text({
          en: 'Hiring software handles sensitive facts about people. This page says how we treat them today, gaps included.',
          fr: 'Un logiciel de recrutement traite des informations sensibles. Cette page dit comment nous les traitons aujourd’hui, lacunes comprises.',
        })}
      />
      <Container className="pb-24">
        <TrustTable />
        <div className="mt-12 flex flex-wrap items-center gap-6">
          <PrimaryLink href="/contact?intent=privacy">{text({ en: 'Make a privacy request', fr: 'Faire une demande vie privée' })}</PrimaryLink>
          <TextLink href="/contact?intent=security">{text({ en: 'Report a security problem', fr: 'Signaler un problème de sécurité' })}</TextLink>
        </div>
      </Container>
    </>
  );
}
