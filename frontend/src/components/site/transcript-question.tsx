'use client';

import { useCallback, useEffect, useState } from 'react';
import { Failure, PRIMARY, Rows, SECONDARY } from '@/components/app/ui';
import { useText } from '@/hooks/use-text';
import { codeInAddress, explain, NO_CODE } from '@/lib/secret-link';
import type { Text } from '@/lib/registry';
import { api } from '@/services/api/client';
import type { TranscriptTypes } from '@/services/api/types';
import { useLocaleStore } from '@/stores/locale-choice';
import { Container } from './ui';

/** What the candidate agrees to. If the meaning changes, raise `terms_version` in the API. */
const TERMS: Text[] = [
  { en: 'The employer can add a written transcript of this interview to AIROS. AIROS does not record sound or video.', fr: 'L’employeur peut ajouter à AIROS une transcription écrite de cet entretien. AIROS n’enregistre ni son ni image.' },
  { en: 'People in the employer’s workspace can read it and quote your words as evidence for or against a criterion of the job.', fr: 'Les personnes de l’espace de l’employeur peuvent la lire et citer vos mots comme preuve pour ou contre un critère du poste.' },
  { en: 'No AI model reads it, and AIROS gives you no score.', fr: 'Aucun modèle d’IA ne la lit, et AIROS ne vous donne aucune note.' },
  { en: 'You can read it here, with this link.', fr: 'Vous pouvez la lire ici, avec ce lien.' },
  { en: 'You can withdraw here at any time. The transcript and the quotes are then deleted from AIROS. Notes that people wrote in their own words stay, and so does any copy the employer keeps elsewhere.', fr: 'Vous pouvez retirer votre accord ici à tout moment. La transcription et les citations sont alors supprimées d’AIROS. Les notes écrites par des personnes avec leurs propres mots restent, comme toute copie que l’employeur garde ailleurs.' },
];

export function TranscriptQuestionView() {
  const text = useText();
  const locale = useLocaleStore((state) => state.locale);
  const [question, setQuestion] = useState<TranscriptTypes.Open | null>(null);
  const [failure, setFailure] = useState<Text | null>(null);
  const [answerFailure, setAnswerFailure] = useState<Text | null>(null);
  const [leaving, setLeaving] = useState(false);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    setFailure(null);
    const code = codeInAddress();
    if (!code) {
      setFailure(NO_CODE);
      return;
    }
    try {
      setQuestion(await api.transcripts.open(code));
    } catch (error) {
      setFailure(explain(error));
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const answer = async (agree: boolean) => {
    setBusy(true);
    setAnswerFailure(null);
    try {
      setQuestion(await api.transcripts.answer(codeInAddress(), agree));
      setLeaving(false);
    } catch (error) {
      setAnswerFailure(explain(error));
    } finally {
      setBusy(false);
    }
  };

  if (!question) {
    return (
      <Container className="py-16">
        <h1 className="mb-8 font-display text-3xl font-semibold sm:text-4xl">{text({ en: 'A transcript of your interview', fr: 'Une transcription de votre entretien' })}</h1>
        {failure ? <Failure message={text(failure)} onRetry={failure === NO_CODE ? undefined : load} /> : <Rows count={4} />}
      </Container>
    );
  }

  const day = (value: string | null) => (value ? new Date(value).toLocaleDateString(locale, { dateStyle: 'long' }) : '');
  const employer = question.workspace_name ?? text({ en: 'The employer', fr: 'L’employeur' });
  const agreed = question.state === 'agreed';

  return (
    <Container className="py-16">
      <p className="break-words text-lg text-site-muted">
        {question.candidate_name}, {question.job_title}
        {question.scheduled_at && `, ${day(question.scheduled_at)}`}
      </p>
      <h1 className="mt-2 max-w-3xl break-words font-display text-3xl font-semibold leading-tight sm:text-4xl">
        {
          {
            asked: text({ en: `${employer} asks to keep a transcript of your interview.`, fr: `${employer} demande à garder une transcription de votre entretien.` }),
            expired: text({ en: 'The time to answer is over.', fr: 'Le délai de réponse est passé.' }),
            refused: text({ en: 'You said no.', fr: 'Vous avez refusé.' }),
            agreed: text({ en: 'You agreed to a transcript.', fr: 'Vous avez accepté une transcription.' }),
            withdrawn: text({ en: 'You withdrew. The transcript is deleted.', fr: 'Vous avez retiré votre accord. La transcription est supprimée.' }),
          }[question.state]
        }
      </h1>

      {question.state !== 'withdrawn' && (
        <ul className="mt-8 max-w-3xl list-disc space-y-3 ps-6 text-lg">
          {TERMS.map((line) => (
            <li key={line.en}>{text(line)}</li>
          ))}
        </ul>
      )}

      <div className="mt-8 max-w-3xl space-y-4">
        {answerFailure && <Failure message={text(answerFailure)} />}
        {question.state === 'asked' && (
          <>
            <p>{text({ en: `You are free to say no. You can answer until ${day(question.expires_at)}.`, fr: `Vous êtes libre de refuser. Vous pouvez répondre jusqu’au ${day(question.expires_at)}.` })}</p>
            <div className="flex flex-wrap gap-3">
              <button type="button" disabled={busy} onClick={() => void answer(true)} className={SECONDARY}>
                {text({ en: 'I agree', fr: 'J’accepte' })}
              </button>
              <button type="button" disabled={busy} onClick={() => void answer(false)} className={SECONDARY}>
                {text({ en: 'I do not agree', fr: 'Je refuse' })}
              </button>
            </div>
          </>
        )}
        {question.state === 'refused' && (
          <>
            <p>{text({ en: `No transcript is kept. You can change your answer until ${day(question.expires_at)}.`, fr: `Aucune transcription n’est gardée. Vous pouvez changer de réponse jusqu’au ${day(question.expires_at)}.` })}</p>
            <button type="button" disabled={busy} onClick={() => void answer(true)} className={SECONDARY}>
              {text({ en: 'I agree after all', fr: 'Finalement, j’accepte' })}
            </button>
          </>
        )}
        {agreed && (
          <>
            <p>{text({ en: 'Keep this link: you need it to read the transcript or to withdraw. If you lose it, ask the employer to delete the transcript.', fr: 'Gardez ce lien : il sert à lire la transcription ou à retirer votre accord. Si vous le perdez, demandez à l’employeur de supprimer la transcription.' })}</p>
            {leaving ? (
              <div className="flex flex-wrap gap-3">
                <button type="button" disabled={busy} onClick={() => void answer(false)} className={PRIMARY}>
                  {text({ en: 'Withdraw and delete it now', fr: 'Retirer mon accord et supprimer' })}
                </button>
                <button type="button" onClick={() => setLeaving(false)} className={SECONDARY}>
                  {text({ en: 'Go back', fr: 'Revenir' })}
                </button>
              </div>
            ) : (
              <button type="button" onClick={() => setLeaving(true)} className={SECONDARY}>
                {text({ en: 'Withdraw', fr: 'Retirer mon accord' })}
              </button>
            )}
          </>
        )}
      </div>

      {agreed && (
        <section aria-labelledby="text-title" className="mt-14 max-w-3xl">
          <h2 id="text-title" className="text-xl font-semibold">{text({ en: 'The transcript', fr: 'La transcription' })}</h2>
          {question.text ? (
            <p className="mt-3 whitespace-pre-wrap break-words leading-relaxed">{question.text}</p>
          ) : (
            <p className="mt-3 text-site-muted">{text({ en: 'Nobody has added a text yet.', fr: 'Personne n’a encore ajouté de texte.' })}</p>
          )}
        </section>
      )}
      <p className="mt-16 max-w-3xl border-t border-site-line pt-6 text-site-muted">
        {text({ en: 'Anyone who has this link can read this page and answer for you.', fr: 'Toute personne qui a ce lien peut lire cette page et répondre à votre place.' })}
      </p>
    </Container>
  );
}
