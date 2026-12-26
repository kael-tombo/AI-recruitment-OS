'use client';

import { useState, type FormEvent } from 'react';
import { GuideQuestions } from '@/components/app/interview-guide';
import { errorText, FIELD, LINK, PRIMARY, SECONDARY } from '@/components/app/ui';
import { useToast } from '@/components/ui/toast';
import { useMe } from '@/hooks/use-me';
import { useText } from '@/hooks/use-text';
import { SOURCE } from '@/lib/applications';
import { cn } from '@/lib/utils';
import { api } from '@/services/api/client';
import type { ApplicationTypes, GuideTypes } from '@/services/api/types';

type Props = { reviewId: string; name: string; questions: GuideTypes.Question[]; evidence: ApplicationTypes.Evidence[]; onChange: () => Promise<void> };

/** A solid thread joins the criterion to its evidence. With no evidence the thread stays broken. */
export function Criterion({ reviewId, name, questions, evidence, onChange }: Props) {
  const text = useText();
  const me = useMe();
  const { push } = useToast();
  const [writing, setWriting] = useState(false);
  const [busy, setBusy] = useState(false);
  const shown = evidence.length > 0;

  const run = async (action: () => Promise<unknown>) => {
    setBusy(true);
    try {
      await action();
      await onChange();
      setWriting(false);
    } catch (error) {
      push('error', errorText(error));
    } finally {
      setBusy(false);
    }
  };

  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    void run(() =>
      api.applications.addEvidence(reviewId, {
        criterion: name,
        source: form.get('source') as ApplicationTypes.Source,
        supports: form.get('supports') === 'yes',
        excerpt: String(form.get('excerpt')),
      }),
    );
  };

  return (
    <li className="relative pb-10 ps-9 last:pb-0">
      <span aria-hidden="true" className={cn('absolute bottom-1 start-[7px] top-4 border-s-2', shown ? 'border-site-accent' : 'border-dashed border-site-muted')} />
      <span aria-hidden="true" className={cn('absolute start-0 top-1.5 h-4 w-4 rounded-full border-2', shown ? 'border-site-accent bg-site-accent' : 'border-site-muted bg-site-page')} />
      <h3 className="text-lg font-semibold leading-snug">{name}</h3>

      {questions.length > 0 && (
        <details className="mt-1">
          <summary className={`min-h-8 cursor-pointer ${LINK}`}>
            {text({ en: 'What to ask', fr: 'Quoi demander' })}
            <span className="sr-only">: {name}</span>
          </summary>
          <div className="py-3">
            <GuideQuestions questions={questions} />
          </div>
        </details>
      )}

      {!shown && <p className="mt-1 text-site-muted">{text({ en: 'No evidence yet.', fr: 'Pas encore de preuve.' })}</p>}
      <ul className="space-y-5 pt-3 empty:hidden">
        {evidence.map((item) => (
          <li key={item.id}>
            <blockquote className="max-w-2xl whitespace-pre-wrap break-words font-voice text-xl leading-snug">{item.quote ?? item.excerpt}</blockquote>
            {item.quote && <p className="mt-1.5 max-w-2xl whitespace-pre-wrap break-words">{item.excerpt}</p>}
            <p className="mt-1.5 flex flex-wrap items-center gap-x-3 text-[0.95rem] text-site-muted">
              {!item.supports && <strong className="font-semibold text-site-text">{text({ en: 'Speaks against', fr: 'Va à l’encontre' })}</strong>}
              <span>
                {text(SOURCE[item.source])}, {text({ en: 'noted by', fr: 'noté par' })} {item.author_name}
              </span>
              {me?.id === item.author_id && (
                <button type="button" disabled={busy} onClick={() => void run(() => api.applications.removeEvidence(reviewId, item.id))} className={`min-h-8 ${LINK}`}>
                  {text({ en: 'Remove', fr: 'Retirer' })}
                  <span className="sr-only">: {item.excerpt.slice(0, 60)}</span>
                </button>
              )}
            </p>
          </li>
        ))}
      </ul>

      {writing ? (
        <form onSubmit={submit} className="mt-4 max-w-2xl space-y-4">
          <label className="block">
            <span className="font-semibold">{text({ en: 'What was shown? Quote it, or say what you saw.', fr: 'Qu’est-ce qui a été montré ? Citez, ou dites ce que vous avez vu.' })}</span>
            <textarea name="excerpt" required minLength={10} maxLength={2000} rows={3} autoFocus className={`${FIELD} mt-1.5 font-voice text-lg`} />
          </label>
          <div className="flex flex-wrap items-end gap-x-6 gap-y-4">
            <label>
              <span className="font-semibold">{text({ en: 'Where', fr: 'Source' })}</span>
              <select name="source" className={`${FIELD} mt-1.5 h-11 py-0`}>
                {Object.entries(SOURCE).map(([id, label]) => (
                  <option key={id} value={id}>
                    {text(label)}
                  </option>
                ))}
              </select>
            </label>
            <fieldset className="flex min-h-11 items-center gap-5">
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
          </div>
          <div className="flex gap-3">
            <button type="submit" disabled={busy} className={PRIMARY}>
              {text({ en: 'Save evidence', fr: 'Enregistrer la preuve' })}
            </button>
            <button type="button" onClick={() => setWriting(false)} className={SECONDARY}>
              {text({ en: 'Cancel', fr: 'Annuler' })}
            </button>
          </div>
        </form>
      ) : (
        <button type="button" onClick={() => setWriting(true)} className={`mt-2 min-h-9 ${LINK}`}>
          {text({ en: 'Add evidence', fr: 'Ajouter une preuve' })}
          <span className="sr-only">: {name}</span>
        </button>
      )}
    </li>
  );
}
