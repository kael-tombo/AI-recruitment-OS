'use client';

import { useCallback, useEffect, useState, type FormEvent } from 'react';
import Link from 'next/link';
import { errorText, Failure, Field, FIELD, LINK, PageTitle, PRIMARY, Rows, SECONDARY } from '@/components/app/ui';
import { useToast } from '@/components/ui/toast';
import { useText } from '@/hooks/use-text';
import { CLAIM_EVIDENCE, CLAIM_KIND, CLAIM_KINDS } from '@/lib/claims';
import { api } from '@/services/api/client';
import type { ShareTypes } from '@/services/api/types';
import { useLocaleStore } from '@/stores/locale-choice';

export default function SharingPage() {
  const text = useText();
  const locale = useLocaleStore((state) => state.locale);
  const { push } = useToast();
  const [claims, setClaims] = useState<ShareTypes.Claim[] | null>(null);
  const [shares, setShares] = useState<ShareTypes.Share[]>([]);
  const [chosen, setChosen] = useState<Set<string>>(new Set());
  const [link, setLink] = useState<{ recipient: string; url: string } | null>(null);
  const [failure, setFailure] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    setFailure(null);
    try {
      const [mine, open] = await Promise.all([api.shares.claims(), api.shares.list()]);
      setShares(open);
      setClaims(mine);
    } catch (error) {
      setFailure(errorText(error));
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  if (failure) return <Failure message={failure} onRetry={load} />;
  if (!claims) return <Rows />;

  const day = (value: string) => new Date(value).toLocaleDateString(locale, { dateStyle: 'medium' });
  const moment = (value: string) => new Date(value).toLocaleString(locale, { dateStyle: 'medium', timeStyle: 'short' });

  const run = async (action: () => Promise<void>) => {
    setBusy(true);
    try {
      await action();
    } catch (error) {
      push('error', errorText(error));
    } finally {
      setBusy(false);
    }
  };

  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const element = event.currentTarget;
    const form = new FormData(element);
    void run(async () => {
      const made = await api.shares.create({
        recipient: String(form.get('recipient')),
        days: Number(form.get('days')),
        show_quotes: form.get('quotes') === 'on',
        claim_ids: Array.from(chosen),
      });
      // After the # so that the code is never sent to a server as part of the address.
      setLink({ recipient: made.recipient, url: `${window.location.origin}/dashboard/shared#${made.code}` });
      setChosen(new Set());
      element.reset();
      await load();
    });
  };

  const toggle = (id: string) => {
    const next = new Set(chosen);
    if (!next.delete(id)) next.add(id);
    setChosen(next);
  };

  return (
    <>
      <PageTitle
        lead={text({
          en: 'Choose what an employer can see, and for how long. You see who opened it, and you can stop at any time.',
          fr: 'Choisissez ce qu’un employeur peut voir, et pendant combien de temps. Vous voyez qui l’a ouvert, et vous pouvez arrêter à tout moment.',
        })}
      >
        {text({ en: 'Sharing', fr: 'Partage' })}
      </PageTitle>

      {link && (
        <section aria-labelledby="link-title" className="mb-12 rounded-md border border-site-accent p-5">
          <h2 id="link-title" className="text-xl font-semibold">
            {text({ en: `Send this link to ${link.recipient}`, fr: `Envoyez ce lien à ${link.recipient}` })}
          </h2>
          <p className="mt-1 max-w-prose text-site-muted">
            {text({
              en: 'Copy it now: it is shown only once. Anyone with the link and an employer account in AIROS can open it.',
              fr: 'Copiez-le maintenant : il n’est affiché qu’une fois. Toute personne qui a le lien et un compte employeur AIROS peut l’ouvrir.',
            })}
          </p>
          <div className="mt-4 flex flex-wrap gap-3">
            <input readOnly value={link.url} aria-label={text({ en: 'Link', fr: 'Lien' })} onFocus={(event) => event.target.select()} className={`${FIELD} h-11 min-w-0 flex-1 basis-64`} />
            <button
              type="button"
              className={PRIMARY}
              onClick={() =>
                void run(async () => {
                  await navigator.clipboard.writeText(link.url);
                  push('success', text({ en: 'Link copied', fr: 'Lien copié' }));
                })
              }
            >
              {text({ en: 'Copy link', fr: 'Copier le lien' })}
            </button>
          </div>
        </section>
      )}

      <div className="grid gap-x-14 gap-y-14 xl:grid-cols-[minmax(0,1fr)_24rem]">
        <section aria-labelledby="new-title">
          <h2 id="new-title" className="text-xl font-semibold">
            {text({ en: 'Share with someone new', fr: 'Partager avec une nouvelle personne' })}
          </h2>
          {claims.length === 0 ? (
            <p className="mt-6 max-w-prose border-t border-site-line pt-6 text-site-muted">
              {text({ en: 'You can share only claims that you confirmed yourself, and there are none yet. ', fr: 'Vous ne pouvez partager que des acquis que vous avez confirmés, et il n’y en a pas encore. ' })}
              <Link href="/dashboard/my-resume" className={LINK}>
                {text({ en: 'Check the claims in my resume', fr: 'Vérifier les acquis de mon CV' })}
              </Link>
            </p>
          ) : (
            <form onSubmit={submit} className="mt-6 space-y-8">
              {CLAIM_KINDS.map((kind) => {
                const group = claims.filter((claim) => claim.kind === kind);
                if (group.length === 0) return null;
                return (
                  <fieldset key={kind}>
                    <legend className="font-semibold">{text(CLAIM_KIND[kind])}</legend>
                    <ul className="mt-2 border-t border-site-line">
                      {group.map((claim) => (
                        <li key={claim.id} className="border-b border-site-line">
                          <label className="flex min-h-14 cursor-pointer items-start gap-3 py-3">
                            <input type="checkbox" checked={chosen.has(claim.id)} onChange={() => toggle(claim.id)} className="mt-1.5 h-4 w-4 shrink-0 accent-airos-teal" />
                            <span className="min-w-0">
                              <span className="block break-words text-lg">{claim.label}</span>
                              <span className="block break-words text-[0.95rem] text-site-muted">
                                {[claim.organization, claim.period, text(CLAIM_EVIDENCE[claim.evidence]), claim.document_name].filter(Boolean).join(', ')}
                              </span>
                            </span>
                          </label>
                        </li>
                      ))}
                    </ul>
                  </fieldset>
                );
              })}
              <div className="grid max-w-2xl gap-6 sm:grid-cols-2">
                <Field label={text({ en: 'Who is it for?', fr: 'Pour qui ?' })}>
                  <input name="recipient" required maxLength={200} className={`${FIELD} h-11`} />
                </Field>
                <Field label={text({ en: 'Stops after', fr: 'S’arrête après' })}>
                  <select name="days" defaultValue="30" className={`${FIELD} h-11 py-0`}>
                    {[7, 30, 90].map((days) => (
                      <option key={days} value={days}>
                        {text({ en: `${days} days`, fr: `${days} jours` })}
                      </option>
                    ))}
                  </select>
                </Field>
              </div>
              <label className="flex max-w-2xl items-start gap-3">
                <input type="checkbox" name="quotes" className="mt-1 h-4 w-4 shrink-0 accent-airos-teal" />
                {text({ en: 'Also show the sentence from my resume behind each claim', fr: 'Montrer aussi la phrase de mon CV derrière chaque acquis' })}
              </label>
              <p className="max-w-prose text-site-muted">{text({ en: 'They will see your name and the claims you ticked. They will not see your resume.', fr: 'On verra votre nom et les acquis cochés. On ne verra pas votre CV.' })}</p>
              <button type="submit" disabled={busy || chosen.size === 0} className={PRIMARY}>
                {text({ en: `Create a link for ${chosen.size} ${chosen.size === 1 ? 'claim' : 'claims'}`, fr: `Créer un lien pour ${chosen.size} acquis` })}
              </button>
            </form>
          )}
        </section>

        <section aria-labelledby="shares-title">
          <h2 id="shares-title" className="text-xl font-semibold">
            {text({ en: 'What you shared', fr: 'Ce que vous avez partagé' })}
          </h2>
          {shares.length === 0 && <p className="mt-6 border-t border-site-line pt-6 text-site-muted">{text({ en: 'Nothing. Only you can see your claims.', fr: 'Rien. Vous seul voyez vos acquis.' })}</p>}
          <ul className="mt-6 border-t border-site-line empty:hidden">
            {shares.map((share) => (
              <li key={share.id} className="border-b border-site-line py-4">
                <p className="break-words text-lg font-semibold">{share.recipient}</p>
                <p className="text-site-muted">
                  {text({ en: `${share.claims} ${share.claims === 1 ? 'claim' : 'claims'}, `, fr: `${share.claims} acquis, ` })}
                  {share.active
                    ? text({ en: `open until ${day(share.expires_at)}`, fr: `ouvert jusqu’au ${day(share.expires_at)}` })
                    : share.revoked_at
                      ? text({ en: `you stopped it on ${day(share.revoked_at)}`, fr: `arrêté par vous le ${day(share.revoked_at)}` })
                      : text({ en: `ended on ${day(share.expires_at)}`, fr: `terminé le ${day(share.expires_at)}` })}
                </p>
                {share.views.length === 0 ? (
                  <p className="mt-2">{text({ en: 'Nobody has opened it.', fr: 'Personne ne l’a ouvert.' })}</p>
                ) : (
                  <ul className="mt-2 space-y-1">
                    {share.views.map((view, index) => (
                      <li key={index}>
                        {text({ en: 'Opened by', fr: 'Ouvert par' })} {view.viewer_name}
                        {view.workspace_name && ` (${view.workspace_name})`}, {moment(view.viewed_at)}
                      </li>
                    ))}
                  </ul>
                )}
                {share.active && (
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() =>
                      void run(async () => {
                        await api.shares.revoke(share.id);
                        await load();
                      })
                    }
                    className={`${SECONDARY} mt-3`}
                  >
                    {text({ en: 'Stop sharing', fr: 'Arrêter le partage' })}
                    <span className="sr-only">: {share.recipient}</span>
                  </button>
                )}
              </li>
            ))}
          </ul>
        </section>
      </div>
    </>
  );
}
