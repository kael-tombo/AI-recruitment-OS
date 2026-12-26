'use client';

import { useState, type FormEvent } from 'react';
import { errorText, FIELD, PRIMARY } from '@/components/app/ui';
import { useToast } from '@/components/ui/toast';
import { useText } from '@/hooks/use-text';
import { ALL_STAGES, needsDecision, SOURCE, STAGE } from '@/lib/applications';
import { api } from '@/services/api/client';
import type { ApplicationTypes } from '@/services/api/types';
import { useLocaleStore } from '@/stores/locale-choice';
import { DecisionLetter } from './letter';

type Stage = ApplicationTypes.Stage;
type Props = { review: ApplicationTypes.Detail; gaps: string[]; initial?: Stage; onDecided: () => Promise<void> };

export function DecisionForm({ review, gaps, initial, onDecided }: Props) {
  const text = useText();
  const { push } = useToast();
  const options = ALL_STAGES.filter((stage) => needsDecision(review.stage, stage));
  const [to, setTo] = useState<Stage | ''>(initial && options.includes(initial) ? initial : '');
  const [busy, setBusy] = useState(false);

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!to) return;
    const reason = String(new FormData(event.currentTarget).get('reason'));
    setBusy(true);
    try {
      await api.applications.decide(review.id, { from_stage: review.stage, to_stage: to, reason });
      push('success', text({ en: 'Decision recorded', fr: 'Décision enregistrée' }));
      await onDecided();
    } catch (error) {
      push('error', errorText(error));
      setBusy(false);
    }
  };

  return (
    <section id="decision" aria-labelledby="decision-title" className="scroll-mt-24 border-t-2 border-site-text pt-5">
      <h2 id="decision-title" className="text-xl font-semibold">
        {text({ en: 'Your decision', fr: 'Votre décision' })}
      </h2>
      {!review.can_decide ? (
        <p className="mt-3 text-site-muted">
          {text({ en: 'You can add evidence. A recruiter or hiring manager decides.', fr: 'Vous pouvez ajouter des preuves. Un recruteur ou un responsable décide.' })}
        </p>
      ) : (
        <form onSubmit={submit} className="mt-4 space-y-5">
          <fieldset>
            <legend className="sr-only">{text({ en: 'Outcome', fr: 'Issue' })}</legend>
            {options.map((stage) => (
              <label key={stage} className="flex min-h-11 items-center gap-3 border-b border-site-line last:border-b-0">
                <input type="radio" name="to" required checked={to === stage} onChange={() => setTo(stage)} className="h-4 w-4 accent-airos-teal" />
                {text(STAGE[stage])}
              </label>
            ))}
          </fieldset>
          {gaps.length > 0 && (
            <div>
              <p className="font-semibold">{text({ en: 'Nobody has written evidence for:', fr: 'Personne n’a écrit de preuve pour :' })}</p>
              <ul className="mt-1 text-site-muted">
                {gaps.map((gap) => (
                  <li key={gap}>{gap}</li>
                ))}
              </ul>
              <p className="mt-2 text-[0.95rem] text-site-muted">{text({ en: 'You can still decide. The gap stays in the record.', fr: 'Vous pouvez décider quand même. Le manque reste dans la trace.' })}</p>
            </div>
          )}
          <label className="block">
            <span className="font-semibold">{text({ en: 'Your reason', fr: 'Votre raison' })}</span>
            <span className="mt-0.5 block text-[0.95rem] text-site-muted">
              {text({ en: 'At least 20 characters. Write what you would tell this person: you can let them read it.', fr: 'Au moins 20 caractères. Écrivez ce que vous diriez à cette personne : vous pourrez la lui montrer.' })}
            </span>
            <textarea name="reason" required minLength={20} maxLength={4000} rows={5} className={`${FIELD} mt-1.5 font-voice text-lg`} />
          </label>
          <button type="submit" disabled={busy || !to} className={`${PRIMARY} w-full`}>
            {text({ en: 'Record decision under my name', fr: 'Enregistrer la décision à mon nom' })}
          </button>
        </form>
      )}
    </section>
  );
}

export function DecisionRecord({ decision, canDecide, onChange }: { decision: ApplicationTypes.Decision; canDecide: boolean; onChange: () => Promise<void> }) {
  const text = useText();
  const locale = useLocaleStore((state) => state.locale);
  return (
    <li className="grid gap-x-10 gap-y-3 border-b border-site-line py-6 md:grid-cols-[14rem_minmax(0,1fr)]">
      <div>
        <p className="font-semibold">
          {text(STAGE[decision.from_stage])} → {text(STAGE[decision.to_stage])}
        </p>
        <p className="text-[0.95rem] text-site-muted">{decision.decided_by_name}</p>
        <p className="text-[0.95rem] text-site-muted">{new Date(decision.created_at).toLocaleString(locale, { dateStyle: 'medium', timeStyle: 'short' })}</p>
      </div>
      <div>
        <p className="max-w-2xl whitespace-pre-wrap break-words font-voice text-xl leading-snug">{decision.reason}</p>
        {decision.evidence_snapshot.length > 0 && (
          <details className="mt-3">
            <summary className="inline-block min-h-8 cursor-pointer font-semibold text-site-accent">{text({ en: 'Evidence at the time', fr: 'Preuves à ce moment' })}</summary>
            <dl className="mt-2 space-y-3">
              {decision.evidence_snapshot.map((row) => (
                <div key={row.criterion}>
                  <dt className="font-semibold">{row.criterion}</dt>
                  {row.evidence.length === 0 && <dd className="text-site-muted">{text({ en: 'No evidence', fr: 'Aucune preuve' })}</dd>}
                  {row.evidence.map((item, index) => (
                    <dd key={index} className="text-site-muted">
                      <span className="font-voice text-lg text-site-text">{item.excerpt}</span> {text(SOURCE[item.source])}, {item.author}
                      {!item.supports && text({ en: ', speaks against', fr: ', va à l’encontre' })}
                    </dd>
                  ))}
                </div>
              ))}
            </dl>
          </details>
        )}
        <DecisionLetter decision={decision} canDecide={canDecide} onChange={onChange} />
      </div>
    </li>
  );
}
