'use client';

import { useEffect, useState, type FormEvent } from 'react';
import { errorText, Failure, Field, FIELD, PageTitle, PRIMARY, SECONDARY } from '@/components/app/ui';
import { useText } from '@/hooks/use-text';
import { CLAIM_EVIDENCE, CLAIM_KIND, CLAIM_KINDS } from '@/lib/claims';
import { api } from '@/services/api/client';
import type { ShareTypes } from '@/services/api/types';
import { useLocaleStore } from '@/stores/locale-choice';

/** Accepts the whole link or only the code after the #. */
const codeIn = (value: string) => value.trim().split('#').pop() ?? '';

export default function SharedPage() {
  const text = useText();
  const locale = useLocaleStore((state) => state.locale);
  const [value, setValue] = useState('');
  const [shared, setShared] = useState<ShareTypes.Opened | null>(null);
  const [failure, setFailure] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  // Fill the field but wait for a click: opening is recorded with the reader's name.
  useEffect(() => {
    if (window.location.hash.length > 1) setValue(window.location.hash.slice(1));
  }, []);

  const open = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setFailure(null);
    try {
      setShared(await api.shares.open(codeIn(value)));
      window.history.replaceState(null, '', window.location.pathname);
    } catch (error) {
      setFailure(errorText(error));
    } finally {
      setBusy(false);
    }
  };

  if (!shared) {
    return (
      <>
        <PageTitle lead={text({ en: 'A person can show you claims they confirmed, for a limited time.', fr: 'Une personne peut vous montrer des acquis qu’elle a confirmés, pour un temps limité.' })}>
          {text({ en: 'Shared with us', fr: 'Partagé avec nous' })}
        </PageTitle>
        <form onSubmit={open} className="max-w-xl space-y-6">
          <Field label={text({ en: 'Link or code', fr: 'Lien ou code' })} hint={text({ en: 'The person sends it to you.', fr: 'La personne vous l’envoie.' })}>
            <input required value={value} maxLength={400} autoComplete="off" spellCheck={false} onChange={(event) => setValue(event.target.value)} className={`${FIELD} h-11`} />
          </Field>
          <p className="text-site-muted">{text({ en: 'They will see your name, your workspace and the time you opened it.', fr: 'Elle verra votre nom, votre espace et l’heure d’ouverture.' })}</p>
          {failure && <Failure message={failure} />}
          <button type="submit" disabled={busy} className={PRIMARY}>
            {text({ en: 'Open', fr: 'Ouvrir' })}
          </button>
        </form>
      </>
    );
  }

  return (
    <>
      <PageTitle
        lead={text({
          en: `Open until ${new Date(shared.expires_at).toLocaleDateString(locale, { dateStyle: 'medium' })}, unless they stop sharing before.`,
          fr: `Ouvert jusqu’au ${new Date(shared.expires_at).toLocaleDateString(locale, { dateStyle: 'medium' })}, sauf si la personne arrête avant.`,
        })}
        actions={
          <button type="button" onClick={() => { setShared(null); setValue(''); }} className={SECONDARY}>
            {text({ en: 'Close', fr: 'Fermer' })}
          </button>
        }
      >
        {shared.owner_name}
      </PageTitle>
      <p className="mb-10 max-w-prose">
        {text({
          en: 'The person confirmed these claims. AIROS has not verified them with an employer, a school or an issuer.',
          fr: 'La personne a confirmé ces acquis. AIROS ne les a vérifiés auprès d’aucun employeur, école ou organisme.',
        })}
      </p>
      {shared.claims.length === 0 && <p className="text-site-muted">{text({ en: 'Nothing is shared any more.', fr: 'Plus rien n’est partagé.' })}</p>}
      <div className="max-w-3xl space-y-10">
        {CLAIM_KINDS.map((kind) => {
          const group = shared.claims.filter((claim) => claim.kind === kind);
          if (group.length === 0) return null;
          return (
            <section key={kind} aria-labelledby={`shared-${kind}`}>
              <h2 id={`shared-${kind}`} className="text-xl font-semibold">
                {text(CLAIM_KIND[kind])}
              </h2>
              <ul className="mt-3 border-t border-site-line">
                {group.map((claim, index) => (
                  <li key={index} className="border-b border-site-line py-4">
                    <p className="break-words text-lg">{claim.label}</p>
                    <p className="break-words text-[0.95rem] text-site-muted">{[claim.organization, claim.period, text(CLAIM_EVIDENCE[claim.evidence])].filter(Boolean).join(', ')}</p>
                    {claim.quote && <blockquote className="mt-2 break-words font-voice text-xl leading-snug">{claim.quote}</blockquote>}
                  </li>
                ))}
              </ul>
            </section>
          );
        })}
      </div>
    </>
  );
}
