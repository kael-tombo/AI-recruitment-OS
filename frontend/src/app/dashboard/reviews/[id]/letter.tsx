'use client';

import { useState, type FormEvent } from 'react';
import { errorText, Field, FIELD, PRIMARY, SECONDARY } from '@/components/app/ui';
import { useToast } from '@/components/ui/toast';
import { useText } from '@/hooks/use-text';
import { api } from '@/services/api/client';
import type { ApplicationTypes } from '@/services/api/types';
import { useLocaleStore } from '@/stores/locale-choice';

/** Opens one recorded decision for the person it is about, and carries their answer. */
export function DecisionLetter({ decision, canDecide, onChange }: { decision: ApplicationTypes.Decision; canDecide: boolean; onChange: () => Promise<void> }) {
  const text = useText();
  const locale = useLocaleStore((state) => state.locale);
  const { push } = useToast();
  const [asking, setAsking] = useState(false);
  const [link, setLink] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const letter = decision.letter;
  const open = letter !== null && !letter.revoked_at && new Date(letter.expires_at) > new Date();
  const day = (value: string) => new Date(value).toLocaleDateString(locale, { dateStyle: 'medium' });
  const references = decision.evidence_snapshot.some((row) => row.evidence.some((item) => item.source === 'reference'));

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

  const create = () =>
    run(async () => {
      const made = await api.letters.create(decision.id);
      // After the # so that the code is never sent to a server as part of the address.
      setLink(`${window.location.origin}/decision#${made.code}`);
      setAsking(false);
      await onChange();
    });

  const reply = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const words = String(new FormData(event.currentTarget).get('reply'));
    void run(async () => {
      await api.letters.reply(letter!.id, words);
      await onChange();
    });
  };

  return (
    <div className="mt-5 max-w-2xl space-y-4">
      {link && (
        <div className="rounded-md border border-site-accent p-4">
          <p className="font-semibold">{text({ en: 'Send this link to the candidate yourself', fr: 'Envoyez vous-même ce lien à la personne' })}</p>
          <p className="mt-1 text-site-muted">{text({ en: 'It is shown only once. Anyone who has it can read the decision.', fr: 'Il n’est affiché qu’une fois. Toute personne qui l’a peut lire la décision.' })}</p>
          <div className="mt-3 flex flex-wrap gap-3">
            <input readOnly value={link} aria-label={text({ en: 'Link for the candidate', fr: 'Lien pour la personne' })} onFocus={(event) => event.target.select()} className={`${FIELD} h-11 min-w-0 flex-1 basis-64`} />
            <button
              type="button"
              className={PRIMARY}
              onClick={() =>
                void run(async () => {
                  await navigator.clipboard.writeText(link);
                  push('success', text({ en: 'Link copied', fr: 'Lien copié' }));
                })
              }
            >
              {text({ en: 'Copy link', fr: 'Copier le lien' })}
            </button>
          </div>
        </div>
      )}

      {letter && (
        <p className="text-site-muted">
          {open
            ? text({ en: `The candidate can read this decision until ${day(letter.expires_at)}. `, fr: `La personne peut lire cette décision jusqu’au ${day(letter.expires_at)}. ` })
            : text({ en: 'The candidate’s link is closed. ', fr: 'Le lien de la personne est fermé. ' })}
          {letter.first_opened_at
            ? text({ en: `First opened on ${day(letter.first_opened_at)}.`, fr: `Ouvert pour la première fois le ${day(letter.first_opened_at)}.` })
            : text({ en: 'Nobody has opened it yet.', fr: 'Personne ne l’a encore ouvert.' })}
        </p>
      )}

      {letter?.answer && (
        <div className="border-s-2 border-site-accent ps-5">
          <h3 className="font-semibold">{text({ en: `The candidate answered on ${day(letter.answered_at!)}`, fr: `La personne a répondu le ${day(letter.answered_at!)}` })}</h3>
          <p className="mt-2 whitespace-pre-wrap break-words font-voice text-xl leading-snug">{letter.answer}</p>
          {letter.reply ? (
            <>
              <h3 className="mt-5 font-semibold">{text({ en: `${letter.replied_by_name} replied on ${day(letter.replied_at!)}`, fr: `${letter.replied_by_name} a répondu le ${day(letter.replied_at!)}` })}</h3>
              <p className="mt-2 whitespace-pre-wrap break-words font-voice text-xl leading-snug">{letter.reply}</p>
            </>
          ) : (
            canDecide && (
              <form onSubmit={reply} className="mt-5 space-y-4">
                <Field
                  label={text({ en: 'Your reply', fr: 'Votre réponse' })}
                  hint={text({ en: 'At least 20 characters. The candidate sees it with your name. To change the decision, record a new one above.', fr: 'Au moins 20 caractères. La personne la voit avec votre nom. Pour changer la décision, enregistrez-en une nouvelle ci-dessus.' })}
                >
                  <textarea name="reply" required minLength={20} maxLength={4000} rows={4} className={`${FIELD} font-voice text-lg`} />
                </Field>
                <button type="submit" disabled={busy} className={PRIMARY}>
                  {text({ en: 'Reply under my name', fr: 'Répondre à mon nom' })}
                </button>
              </form>
            )
          )}
        </div>
      )}

      {canDecide && asking && (
        <div className="rounded-md border border-site-muted/60 bg-site-panel p-4">
          <p className="font-semibold">{text({ en: 'The candidate will read', fr: 'La personne lira' })}</p>
          <ul className="mt-2 list-disc space-y-1 ps-5">
            <li>{text({ en: 'the reason above, word for word', fr: 'la raison ci-dessus, mot pour mot' })}</li>
            <li>{text({ en: 'the evidence at the time, and the criteria without any', fr: 'les preuves à ce moment, et les critères qui n’en ont pas' })}</li>
            <li>{text({ en: `the name of the person who decided: ${decision.decided_by_name}`, fr: `le nom de la personne qui a décidé : ${decision.decided_by_name}` })}</li>
          </ul>
          <p className="mt-3">
            {references
              ? text({ en: 'They will see that a reference was used, but not its text. They will not see who wrote each observation. They can answer once, for 60 days.', fr: 'Elle verra qu’une référence a servi, mais pas son texte. Elle ne verra pas qui a écrit chaque observation. Elle peut répondre une fois, pendant 60 jours.' })
              : text({ en: 'They will not see who wrote each observation. They can answer once, for 60 days.', fr: 'Elle ne verra pas qui a écrit chaque observation. Elle peut répondre une fois, pendant 60 jours.' })}
          </p>
          <div className="mt-4 flex flex-wrap gap-3">
            <button type="button" disabled={busy} onClick={() => void create()} className={PRIMARY}>
              {text({ en: 'Create the link', fr: 'Créer le lien' })}
            </button>
            <button type="button" onClick={() => setAsking(false)} className={SECONDARY}>
              {text({ en: 'Cancel', fr: 'Annuler' })}
            </button>
          </div>
        </div>
      )}

      {canDecide && !asking && (
        <div className="flex flex-wrap gap-3">
          <button type="button" onClick={() => { setLink(null); setAsking(true); }} className={SECONDARY}>
            {letter ? text({ en: 'Make a new link', fr: 'Créer un nouveau lien' }) : text({ en: 'Let the candidate read this', fr: 'Laisser la personne lire ceci' })}
          </button>
          {open && (
            <button
              type="button"
              disabled={busy}
              onClick={() =>
                void run(async () => {
                  await api.letters.revoke(letter.id);
                  setLink(null);
                  await onChange();
                })
              }
              className={SECONDARY}
            >
              {text({ en: 'Close the link', fr: 'Fermer le lien' })}
            </button>
          )}
        </div>
      )}
    </div>
  );
}
