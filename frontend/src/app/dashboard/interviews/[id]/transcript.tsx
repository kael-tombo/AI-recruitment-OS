'use client';

import Link from 'next/link';
import { useCallback, useEffect, useRef, useState, type ChangeEvent, type FormEvent } from 'react';
import { errorText, Failure, Field, FIELD, LINK, PRIMARY, Rows, SECONDARY } from '@/components/app/ui';
import { useToast } from '@/components/ui/toast';
import { useText } from '@/hooks/use-text';
import { api } from '@/services/api/client';
import type { TranscriptTypes } from '@/services/api/types';
import { useLocaleStore } from '@/stores/locale-choice';

/** The candidate says yes first. Then a person adds the text and notes what its words show. */
export function Transcript({ interviewId, cancelled }: { interviewId: string; cancelled: boolean }) {
  const text = useText();
  const locale = useLocaleStore((state) => state.locale);
  const { push } = useToast();
  const [data, setData] = useState<TranscriptTypes.Transcript | null>(null);
  const [failure, setFailure] = useState<string | null>(null);
  const [link, setLink] = useState<string | null>(null);
  const [draft, setDraft] = useState('');
  const [quote, setQuote] = useState('');
  const [deleting, setDeleting] = useState(false);
  const [busy, setBusy] = useState(false);
  const words = useRef<HTMLDivElement>(null);

  const load = useCallback(async () => {
    setFailure(null);
    try {
      setData(await api.transcripts.get(interviewId));
    } catch (error) {
      setFailure(errorText(error));
    }
  }, [interviewId]);

  useEffect(() => {
    void load();
  }, [load]);

  const run = async (action: () => Promise<void>) => {
    setBusy(true);
    try {
      await action();
    } catch (error) {
      push('error', errorText(error));
      await load(); // the candidate may have answered or withdrawn meanwhile
    } finally {
      setBusy(false);
    }
  };

  const ask = () =>
    run(async () => {
      const { code, ...asked } = await api.transcripts.ask(interviewId);
      // After the # so that the code is never sent to a server as part of the address.
      setLink(`${window.location.origin}/interview-transcript#${code}`);
      setData(asked);
    });

  const readFile = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file) setDraft(await file.text());
  };

  const takeSelection = () => {
    const selection = window.getSelection();
    const picked = selection?.toString().trim();
    if (picked && selection?.anchorNode && words.current?.contains(selection.anchorNode)) setQuote(picked.slice(0, 600));
  };

  const addEvidence = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    void run(async () => {
      await api.transcripts.addEvidence(data!.id!, {
        criterion: String(values.get('criterion')),
        supports: values.get('supports') === 'yes',
        quote,
        excerpt: String(values.get('excerpt')),
      });
      form.reset();
      setQuote('');
      await load();
      push('success', text({ en: 'Saved in the application review', fr: 'Enregistré dans l’examen de la candidature' }));
    });
  };

  if (failure) return <Failure message={failure} onRetry={load} />;
  if (!data) return <Rows count={2} />;
  const day = (value: string | null) => (value ? new Date(value).toLocaleDateString(locale, { dateStyle: 'medium' }) : '');

  const state = {
    not_asked: text({ en: 'The candidate has not been asked.', fr: 'La question n’a pas été posée à la personne.' }),
    asked: text({ en: `Waiting for the candidate. They can answer until ${day(data.expires_at)}.`, fr: `En attente de la personne. Elle peut répondre jusqu’au ${day(data.expires_at)}.` }),
    expired: text({ en: 'The candidate did not answer in time.', fr: 'La personne n’a pas répondu à temps.' }),
    refused: text({ en: `The candidate said no on ${day(data.answered_at)}. This must not count against them.`, fr: `La personne a refusé le ${day(data.answered_at)}. Cela ne doit pas jouer contre elle.` }),
    agreed: text({ en: `The candidate agreed on ${day(data.answered_at)}. They can withdraw at any time.`, fr: `La personne a accepté le ${day(data.answered_at)}. Elle peut changer d’avis à tout moment.` }),
    withdrawn: text({ en: `The candidate withdrew on ${day(data.withdrawn_at)}. The transcript and its quotes are deleted.`, fr: `La personne a retiré son accord le ${day(data.withdrawn_at)}. La transcription et ses citations sont supprimées.` }),
  }[data.state];

  return (
    <div className="space-y-5 text-site-text">
      <p className="max-w-2xl text-site-muted">
        {text({
          en: 'AIROS does not record the interview. If you have a written transcript, the candidate must agree before you add it.',
          fr: 'AIROS n’enregistre pas l’entretien. Si vous avez une transcription écrite, la personne doit donner son accord avant que vous l’ajoutiez.',
        })}
      </p>
      <p role="status" className="font-semibold">{state}</p>

      {data.state !== 'agreed' && !cancelled && (
        <button type="button" disabled={busy} onClick={() => void ask()} className={data.state === 'not_asked' ? PRIMARY : SECONDARY}>
          {data.state === 'not_asked' ? text({ en: 'Ask the candidate', fr: 'Demander à la personne' }) : text({ en: 'Ask again with a new link', fr: 'Redemander avec un nouveau lien' })}
        </button>
      )}

      {link && data.state === 'asked' && (
        <div className="rounded-md border border-site-accent p-4">
          <p className="font-semibold">{text({ en: 'Send this link to the candidate yourself', fr: 'Envoyez vous-même ce lien à la personne' })}</p>
          <p className="mt-1 text-site-muted">{text({ en: 'It is shown only once. Do not answer in their place.', fr: 'Il n’est affiché qu’une fois. Ne répondez pas à sa place.' })}</p>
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

      {data.state === 'agreed' && data.text === null && (
        <form
          className="space-y-4"
          onSubmit={(event) => {
            event.preventDefault();
            void run(async () => {
              setData(await api.transcripts.putText(data.id!, draft));
              setDraft('');
            });
          }}
        >
          <Field label={text({ en: 'Text file (optional)', fr: 'Fichier texte (facultatif)' })} hint={text({ en: 'TXT, VTT or SRT. It fills the box below.', fr: 'TXT, VTT ou SRT. Il remplit le champ ci-dessous.' })}>
            <input type="file" accept=".txt,.vtt,.srt,text/plain" onChange={(event) => void readFile(event)} className="block w-full text-base" />
          </Field>
          <Field label={text({ en: 'Transcript', fr: 'Transcription' })} hint={text({ en: 'The candidate can read it with their link.', fr: 'La personne peut la lire avec son lien.' })}>
            <textarea value={draft} onChange={(event) => setDraft(event.target.value)} required minLength={20} maxLength={200_000} rows={8} className={FIELD} />
          </Field>
          <button type="submit" disabled={busy} className={PRIMARY}>
            {text({ en: 'Save transcript', fr: 'Enregistrer la transcription' })}
          </button>
        </form>
      )}

      {data.text !== null && (
        <>
          {/* eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex -- a scrolling region must be reachable by keyboard */}
          <div ref={words} role="region" tabIndex={0} aria-label={text({ en: 'Transcript', fr: 'Transcription' })} onMouseUp={takeSelection} onTouchEnd={takeSelection} onKeyUp={takeSelection} className="max-h-96 overflow-y-auto whitespace-pre-wrap break-words rounded-md border border-site-line p-4 leading-relaxed">
            {data.text}
          </div>
          <p className="flex flex-wrap items-center gap-x-4 gap-y-2 text-[0.95rem] text-site-muted">
            <span>{text({ en: `Added by ${data.text_added_by_name} on ${day(data.text_added_at)}`, fr: `Ajoutée par ${data.text_added_by_name} le ${day(data.text_added_at)}` })}</span>
            {deleting ? (
              <>
                <span>{text({ en: 'Its quotes go too. This cannot be undone.', fr: 'Ses citations aussi. C’est définitif.' })}</span>
                <button
                  type="button"
                  disabled={busy}
                  className={LINK}
                  onClick={() =>
                    void run(async () => {
                      setData(await api.transcripts.deleteText(data.id!));
                      setDeleting(false);
                    })
                  }
                >
                  {text({ en: 'Delete it', fr: 'La supprimer' })}
                </button>
                <button type="button" className={LINK} onClick={() => setDeleting(false)}>
                  {text({ en: 'Keep it', fr: 'La garder' })}
                </button>
              </>
            ) : (
              <button type="button" className={LINK} onClick={() => setDeleting(true)}>
                {text({ en: 'Delete transcript', fr: 'Supprimer la transcription' })}
              </button>
            )}
          </p>

          {data.application_id && data.criteria.length > 0 ? (
            <form onSubmit={addEvidence} className="space-y-4 border-t border-site-line pt-5">
              <h3 className="text-lg font-semibold">{text({ en: 'Note what the words show', fr: 'Noter ce que montrent les mots' })}</h3>
              <Field label={text({ en: 'Quote', fr: 'Citation' })} hint={text({ en: 'Select words in the transcript, or copy them here. They must match.', fr: 'Sélectionnez des mots dans la transcription, ou copiez-les ici. Ils doivent correspondre.' })}>
                <textarea value={quote} onChange={(event) => setQuote(event.target.value)} required minLength={10} maxLength={600} rows={2} className={`${FIELD} font-voice text-lg`} />
              </Field>
              <Field label={text({ en: 'Criterion', fr: 'Critère' })}>
                <select name="criterion" className={`${FIELD} h-11 py-0`}>
                  {data.criteria.map((criterion) => (
                    <option key={criterion}>{criterion}</option>
                  ))}
                </select>
              </Field>
              <Field label={text({ en: 'What does it show?', fr: 'Qu’est-ce que cela montre ?' })} hint={text({ en: 'In your own words. This note stays if the transcript is deleted.', fr: 'Avec vos mots. Cette note reste si la transcription est supprimée.' })}>
                <textarea name="excerpt" required minLength={10} maxLength={2000} rows={2} className={FIELD} />
              </Field>
              <fieldset className="flex min-h-11 flex-wrap items-center gap-5">
                <legend className="sr-only">{text({ en: 'Does it support the criterion?', fr: 'Cela soutient-il le critère ?' })}</legend>
                {[
                  { value: 'yes', label: text({ en: 'Supports it', fr: 'Le soutient' }) },
                  { value: 'no', label: text({ en: 'Speaks against it', fr: 'Va à l’encontre' }) },
                ].map((option) => (
                  <label key={option.value} className="flex items-center gap-2">
                    <input type="radio" name="supports" value={option.value} defaultChecked={option.value === 'yes'} className="h-4 w-4 accent-airos-teal" />
                    {option.label}
                  </label>
                ))}
              </fieldset>
              <button type="submit" disabled={busy} className={PRIMARY}>
                {text({ en: 'Save evidence', fr: 'Enregistrer la preuve' })}
              </button>
            </form>
          ) : (
            <p className="text-site-muted">{text({ en: 'To note evidence, the candidate needs an application for this job, and the job needs criteria.', fr: 'Pour noter une preuve, il faut une candidature à ce poste et des critères sur le poste.' })}</p>
          )}
        </>
      )}

      {data.evidence.length > 0 && data.application_id && (
        <section aria-labelledby="quoted-title" className="border-t border-site-line pt-5">
          <h3 id="quoted-title" className="text-lg font-semibold">{text({ en: 'Evidence from this interview', fr: 'Preuves tirées de cet entretien' })}</h3>
          <ul className="mt-3 space-y-5">
            {data.evidence.map((item) => (
              <li key={item.id}>
                <p className="font-semibold">{item.criterion}</p>
                <blockquote className="mt-1 whitespace-pre-wrap break-words font-voice text-xl leading-snug">{item.quote}</blockquote>
                <p className="mt-1 break-words">{item.excerpt}</p>
                <p className="mt-1 text-[0.95rem] text-site-muted">
                  {!item.supports && `${text({ en: 'Speaks against', fr: 'Va à l’encontre' })}. `}
                  {text({ en: 'Noted by', fr: 'Noté par' })} {item.author_name}
                </p>
              </li>
            ))}
          </ul>
          <Link href={`/dashboard/reviews/${data.application_id}`} className={`mt-4 inline-flex min-h-9 items-center ${LINK}`}>
            {text({ en: 'Open the application review', fr: 'Ouvrir l’examen de la candidature' })}
          </Link>
        </section>
      )}
    </div>
  );
}
