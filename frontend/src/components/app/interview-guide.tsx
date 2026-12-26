'use client';

import { useCallback, useEffect, useState } from 'react';
import { useToast } from '@/components/ui/toast';
import { useText } from '@/hooks/use-text';
import type { Text } from '@/lib/registry';
import { api } from '@/services/api/client';
import type { GuideTypes } from '@/services/api/types';
import { useLocaleStore } from '@/stores/locale-choice';
import { errorText, Failure, Field, FIELD, LINK, PRIMARY, Rows, SECONDARY } from './ui';

const POLL_MS = 3000;
const WAITING_POLL_MS = 30_000;
const ACTIVE = ['queued', 'running'];
const MAX_QUESTIONS = 40;

const TOPIC: Record<string, Text> = {
  age: { en: 'age', fr: 'l’âge' },
  family: { en: 'family', fr: 'la famille' },
  health: { en: 'health or disability', fr: 'la santé ou le handicap' },
  religion: { en: 'religion', fr: 'la religion' },
  origin: { en: 'origin or nationality', fr: 'l’origine ou la nationalité' },
  orientation: { en: 'orientation or gender identity', fr: 'l’orientation ou l’identité de genre' },
  beliefs: { en: 'politics or union membership', fr: 'les opinions politiques ou syndicales' },
  past_pay: { en: 'past salary', fr: 'l’ancien salaire' },
};

function warningText(warning: GuideTypes.Warning): Text {
  if (warning.code === 'no_question') return { en: `Nothing is asked about “${warning.criterion}”.`, fr: `Aucune question ne porte sur « ${warning.criterion} ».` };
  if (warning.code === 'not_in_job') return { en: `“${warning.criterion}” is no longer a criterion of this job.`, fr: `« ${warning.criterion} » n’est plus un critère de ce poste.` };
  const topic = TOPIC[warning.topic ?? ''] ?? { en: 'a protected topic', fr: 'un sujet protégé' };
  return {
    en: `A question under “${warning.criterion}” seems to ask about ${topic.en}. That can be unlawful, and it says nothing about the work.`,
    fr: `Une question sous « ${warning.criterion} » semble porter sur ${topic.fr}. Cela peut être illégal, et n’apprend rien sur le travail.`,
  };
}

function Warnings({ items }: { items: GuideTypes.Warning[] }) {
  const text = useText();
  if (items.length === 0) return null;
  return (
    <div role="status" className="rounded-md border border-site-muted/60 bg-site-panel p-4">
      <p className="font-semibold">{text({ en: 'Check before you use it', fr: 'À vérifier avant usage' })}</p>
      <ul className="mt-2 list-disc space-y-1 ps-5">
        {items.map((warning, index) => (
          <li key={index}>{text(warningText(warning))}</li>
        ))}
      </ul>
    </div>
  );
}

function Editor({ guide, criteria, onChange }: { guide: GuideTypes.Guide; criteria: string[]; onChange: () => Promise<void> }) {
  const text = useText();
  const { push } = useToast();
  const [questions, setQuestions] = useState(guide.questions);
  const [warnings, setWarnings] = useState(guide.warnings);
  const [accepted, setAccepted] = useState(false);
  const [busy, setBusy] = useState(false);

  const change = (next: GuideTypes.Question[]) => {
    setQuestions(next);
    setAccepted(false);
  };
  const set = (index: number, part: Partial<GuideTypes.Question>) => change(questions.map((q, i) => (i === index ? { ...q, ...part } : q)));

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

  const save = async () => {
    const saved = await api.guides.edit(guide.id, questions);
    setWarnings(saved.warnings);
    return saved.warnings;
  };

  const approve = async () => {
    const found = await save();
    // Warnings the person has not seen yet stop the approval, and are shown.
    const seen = JSON.stringify(found) === JSON.stringify(warnings);
    if (found.length > 0 && !(accepted && seen)) {
      setAccepted(false);
      return;
    }
    await api.guides.approve(guide.id, questions, found.length > 0);
    await onChange();
  };

  // A criterion that left the job keeps its questions in sight until someone removes them.
  const shown = Array.from(new Set([...criteria, ...questions.map((q) => q.criterion)]));

  return (
    <form
      className="space-y-8"
      onSubmit={(event) => {
        event.preventDefault();
        void run(approve);
      }}
    >
      <p className="max-w-prose text-site-muted">
        {guide.origin === 'ai'
          ? text({ en: 'An AI model wrote this draft from the job, without seeing any applicant. Change what is wrong. Nobody uses it until you approve it.', fr: 'Un modèle d’IA a écrit ce brouillon à partir du poste, sans voir aucune candidature. Corrigez ce qui ne va pas. Personne ne l’utilise avant votre validation.' })
          : text({ en: 'Write what you will ask every applicant. Nobody uses it until you approve it.', fr: 'Écrivez ce que vous demanderez à chaque personne. Personne ne l’utilise avant votre validation.' })}
      </p>
      <ol className="space-y-10">
        {shown.map((criterion) => (
          <li key={criterion}>
            <h3 className="text-lg font-semibold">{criterion}</h3>
            {questions.map((item, index) =>
              item.criterion !== criterion ? null : (
                <fieldset key={index} className="mt-4 max-w-3xl space-y-4 border-s-2 border-site-line ps-5">
                  <legend className="sr-only">{text({ en: `Question about ${criterion}`, fr: `Question sur ${criterion}` })}</legend>
                  <Field label={text({ en: 'Question', fr: 'Question' })}>
                    <textarea required minLength={10} maxLength={500} rows={2} value={item.question} onChange={(e) => set(index, { question: e.target.value })} className={FIELD} />
                  </Field>
                  <Field label={text({ en: 'What to listen for', fr: 'Ce qu’il faut écouter' })}>
                    <textarea required minLength={5} maxLength={800} rows={2} value={item.look_for} onChange={(e) => set(index, { look_for: e.target.value })} className={FIELD} />
                  </Field>
                  <Field label={text({ en: 'If the answer is vague (optional)', fr: 'Si la réponse est vague (facultatif)' })}>
                    <textarea maxLength={500} rows={1} value={item.follow_up ?? ''} onChange={(e) => set(index, { follow_up: e.target.value || null })} className={FIELD} />
                  </Field>
                  <button type="button" onClick={() => change(questions.filter((_, i) => i !== index))} className={`min-h-9 ${LINK}`}>
                    {text({ en: 'Remove this question', fr: 'Retirer cette question' })}
                  </button>
                </fieldset>
              ),
            )}
            {criteria.includes(criterion) && questions.length < MAX_QUESTIONS && (
              <button type="button" onClick={() => change([...questions, { criterion, question: '', look_for: '', follow_up: null }])} className={`mt-3 min-h-9 ${LINK}`}>
                {text({ en: 'Add a question', fr: 'Ajouter une question' })}
                <span className="sr-only">: {criterion}</span>
              </button>
            )}
          </li>
        ))}
      </ol>
      <Warnings items={warnings} />
      {warnings.length > 0 && (
        <label className="flex items-start gap-3">
          <input type="checkbox" checked={accepted} onChange={(e) => setAccepted(e.target.checked)} className="mt-1 h-4 w-4 accent-airos-teal" />
          {text({ en: 'I read these points and want to approve the guide as it is.', fr: 'J’ai lu ces points et je veux valider le guide tel quel.' })}
        </label>
      )}
      <div className="flex flex-wrap gap-3">
        <button type="submit" disabled={busy || questions.length === 0} className={PRIMARY}>
          {text({ en: 'Approve this guide', fr: 'Valider ce guide' })}
        </button>
        <button type="button" disabled={busy} onClick={(event) => event.currentTarget.form?.reportValidity() && void run(async () => {
          await save();
          push('success', text({ en: 'Draft saved', fr: 'Brouillon enregistré' }));
        })} className={SECONDARY}>
          {text({ en: 'Save draft', fr: 'Enregistrer le brouillon' })}
        </button>
        <button type="button" disabled={busy} onClick={() => void run(async () => {
          await api.guides.discard(guide.id);
          await onChange();
        })} className={SECONDARY}>
          {text({ en: 'Discard draft', fr: 'Jeter le brouillon' })}
        </button>
      </div>
    </form>
  );
}

export function GuideQuestions({ questions }: { questions: GuideTypes.Question[] }) {
  const text = useText();
  return (
    <ul className="space-y-4">
      {questions.map((item, index) => (
        <li key={index} className="max-w-3xl">
          <p className="font-voice text-xl leading-snug">{item.question}</p>
          <p className="mt-1 text-[0.95rem] text-site-muted">
            {text({ en: 'Listen for: ', fr: 'À écouter : ' })}
            {item.look_for}
          </p>
          {item.follow_up && (
            <p className="mt-1 text-[0.95rem] text-site-muted">
              {text({ en: 'If vague: ', fr: 'Si c’est vague : ' })}
              {item.follow_up}
            </p>
          )}
        </li>
      ))}
    </ul>
  );
}

/** The questions for one job: the approved ones, and the draft that a person is working on. */
export function InterviewGuide({ jobId }: { jobId: string }) {
  const text = useText();
  const locale = useLocaleStore((state) => state.locale);
  const { push } = useToast();
  const [guides, setGuides] = useState<GuideTypes.OfJob | null>(null);
  const [failure, setFailure] = useState<string | null>(null);
  const [brain, setBrain] = useState<{ available: boolean; reason: string | null } | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    setFailure(null);
    try {
      setGuides(await api.guides.ofJob(jobId));
    } catch (error) {
      setFailure(errorText(error));
    }
  }, [jobId]);

  useEffect(() => {
    void load();
    api.brain.status().then(setBrain, (error) => setBrain({ available: false, reason: errorText(error) }));
  }, [load]);

  const draft = guides?.draft ?? null;
  const working = draft !== null && ACTIVE.includes(draft.status);
  const waiting = working && draft.waiting_until !== null;
  useEffect(() => {
    if (!working) return;
    // A poll that fails is tried again. It is never read as a result.
    const timer = setInterval(() => void api.guides.ofJob(jobId).then(setGuides, () => undefined), waiting ? WAITING_POLL_MS : POLL_MS);
    return () => clearInterval(timer);
  }, [working, waiting, jobId]);

  if (failure) return <Failure message={failure} onRetry={load} />;
  if (!guides) return <Rows count={2} />;
  const { approved, criteria } = guides;

  const act = async (action: () => Promise<unknown>) => {
    setBusy(true);
    try {
      await action();
      await load();
    } catch (error) {
      push('error', errorText(error));
    } finally {
      setBusy(false);
    }
  };
  const start = (origin: 'ai' | 'person') => act(() => api.guides.start(jobId, origin, locale === 'fr' ? 'fr' : 'en'));

  return (
    <div className="space-y-8">
      {approved && (
        <div className="space-y-6">
          <p className="text-site-muted">
            {text({
              en: `Version ${approved.version}, approved by ${approved.approved_by_name} on ${new Date(approved.approved_at ?? 0).toLocaleDateString(locale, { dateStyle: 'medium' })}.`,
              fr: `Version ${approved.version}, validée par ${approved.approved_by_name} le ${new Date(approved.approved_at ?? 0).toLocaleDateString(locale, { dateStyle: 'medium' })}.`,
            })}
            {approved.origin === 'ai' && ` ${text({ en: 'The first draft was written by AI.', fr: 'Le premier jet a été écrit par l’IA.' })}`}
          </p>
          <Warnings items={approved.warnings} />
          <ol className="space-y-6 border-t border-site-line pt-6">
            {Array.from(new Set(approved.questions.map((q) => q.criterion))).map((criterion) => (
              <li key={criterion}>
                <h3 className="mb-2 font-semibold">{criterion}</h3>
                <GuideQuestions questions={approved.questions.filter((q) => q.criterion === criterion)} />
              </li>
            ))}
          </ol>
        </div>
      )}

      {draft && working && (
        <div className="flex flex-wrap items-center gap-4 rounded-md border border-site-line p-4" role="status">
          <p className="min-w-0 flex-1 basis-64">
            {draft.waiting_until
              ? text({
                  en: `The AI service is busy. It will try again on ${new Date(draft.waiting_until).toLocaleString(locale, { dateStyle: 'medium', timeStyle: 'short' })}.`,
                  fr: `Le service d’IA est occupé. Il réessaiera le ${new Date(draft.waiting_until).toLocaleString(locale, { dateStyle: 'medium', timeStyle: 'short' })}.`,
                })
              : draft.error
                ? text({ en: 'The AI service is not answering. AIROS keeps trying.', fr: 'Le service d’IA ne répond pas. AIROS continue d’essayer.' })
                : text({ en: 'The AI is writing a draft.', fr: 'L’IA écrit un brouillon.' })}{' '}
            {text({ en: 'You can leave this page.', fr: 'Vous pouvez quitter cette page.' })}
          </p>
          {guides.can_edit && (draft.waiting_until || draft.error) && (
            <button
              type="button"
              disabled={busy}
              onClick={() =>
                void act(async () => {
                  await api.guides.discard(draft.id);
                  await api.guides.start(jobId, 'person', locale === 'fr' ? 'fr' : 'en');
                })
              }
              className={SECONDARY}
            >
              {text({ en: 'Write it yourself instead', fr: 'L’écrire vous-même' })}
            </button>
          )}
          <button type="button" disabled={busy} onClick={() => void act(() => api.guides.discard(draft.id))} className={SECONDARY}>
            {text({ en: 'Stop', fr: 'Arrêter' })}
          </button>
        </div>
      )}

      {draft?.status === 'succeeded' && (
        <section aria-labelledby="draft-title">
          <h3 id="draft-title" className="mb-3 text-xl font-semibold">
            {approved ? text({ en: 'Draft of the next version', fr: 'Brouillon de la prochaine version' }) : text({ en: 'Draft', fr: 'Brouillon' })}
          </h3>
          <Editor key={draft.id} guide={draft} criteria={criteria} onChange={load} />
        </section>
      )}

      {draft && ['failed', 'cancelled'].includes(draft.status) && (
        <p role="alert" className="rounded-md border border-danger-600 p-4">
          {text({ en: 'No draft was made. ', fr: 'Aucun brouillon n’a été créé. ' })}
          {draft.error}
        </p>
      )}

      {guides.can_edit && !working && draft?.status !== 'succeeded' && (
        <div>
          {criteria.length === 0 ? (
            <p className="text-site-muted">{text({ en: 'Add criteria to the job first. The questions come from them.', fr: 'Ajoutez d’abord des critères au poste. Les questions en découlent.' })}</p>
          ) : (
            <>
              {!approved && (
                <p className="max-w-prose text-site-muted">
                  {text({ en: 'Ask everyone the same questions, so you compare answers and not conversations.', fr: 'Posez les mêmes questions à tout le monde : vous comparez des réponses, pas des conversations.' })}
                </p>
              )}
              <div className="mt-4 flex flex-wrap gap-3">
                <button type="button" disabled={busy || !brain?.available} aria-describedby="guide-ai-note" onClick={() => void start('ai')} className={PRIMARY}>
                  {text({ en: 'Draft with AI', fr: 'Brouillon par l’IA' })}
                </button>
                <button type="button" disabled={busy} onClick={() => void start('person')} className={SECONDARY}>
                  {text({ en: 'Write it yourself', fr: 'L’écrire vous-même' })}
                </button>
              </div>
              <p id="guide-ai-note" className="mt-3 max-w-prose text-[0.95rem] text-site-muted">
                {brain && !brain.available
                  ? text({ en: 'AI drafts are switched off here. You can write the guide yourself.', fr: 'Les brouillons par l’IA sont désactivés ici. Vous pouvez écrire le guide vous-même.' })
                  : text({
                      en: 'The AI service receives the title, the description and the criteria. It keeps a copy. Applicants are never sent.',
                      fr: 'Le service d’IA reçoit l’intitulé, la description et les critères. Il en garde une copie. Aucune candidature n’est envoyée.',
                    })}
              </p>
            </>
          )}
        </div>
      )}
      {!guides.can_edit && !approved && <p className="text-site-muted">{text({ en: 'No guide has been approved for this job yet.', fr: 'Aucun guide n’a encore été validé pour ce poste.' })}</p>}
    </div>
  );
}
