'use client';

import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Failure, Field, FIELD, PRIMARY, Rows } from '@/components/app/ui';
import { useText } from '@/hooks/use-text';
import { SOURCE } from '@/lib/applications';
import type { Text } from '@/lib/registry';
import { api } from '@/services/api/client';
import type { ApplicationTypes, LetterTypes } from '@/services/api/types';
import { useLocaleStore } from '@/stores/locale-choice';
import { Container } from './ui';

const OUTCOME: Record<ApplicationTypes.Stage, Text> = {
  rejected: { en: 'You were not selected.', fr: 'Votre candidature n’a pas été retenue.' },
  offer: { en: 'The employer decided to make you an offer.', fr: 'L’employeur a décidé de vous faire une offre.' },
  hired: { en: 'The employer decided to hire you.', fr: 'L’employeur a décidé de vous embaucher.' },
  applied: { en: 'Your application was opened again.', fr: 'Votre candidature a été rouverte.' },
  screening: { en: 'Your application was opened again.', fr: 'Votre candidature a été rouverte.' },
  interview: { en: 'Your application was opened again.', fr: 'Votre candidature a été rouverte.' },
};

const NO_CODE: Text = {
  en: 'This page needs the full link that the employer sent you. Part of it may be missing.',
  fr: 'Cette page a besoin du lien complet envoyé par l’employeur. Il en manque peut-être une partie.',
};
const NOTHING: Text = {
  en: 'This link does not open anything. It may have expired. Ask the employer for a new one.',
  fr: 'Ce lien n’ouvre rien. Il a peut-être expiré. Demandez-en un nouveau à l’employeur.',
};
const TOO_MANY: Text = { en: 'Too many tries. Wait a minute and try again.', fr: 'Trop d’essais. Patientez une minute puis réessayez.' };
const OTHER: Text = { en: 'This did not work. Try again in a moment.', fr: 'Cela n’a pas fonctionné. Réessayez dans un instant.' };

const explain = (error: unknown): Text => {
  const status = (error as { status?: number })?.status;
  return status === 404 ? NOTHING : status === 429 ? TOO_MANY : OTHER;
};

/** The part after # never reaches a server as part of the address. */
const codeInAddress = () => window.location.hash.slice(1);

export function DecisionLetterView() {
  const text = useText();
  const locale = useLocaleStore((state) => state.locale);
  const [letter, setLetter] = useState<LetterTypes.Open | null>(null);
  const [failure, setFailure] = useState<Text | null>(null);
  const [answerFailure, setAnswerFailure] = useState<Text | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    setFailure(null);
    const code = codeInAddress();
    if (!code) {
      setFailure(NO_CODE);
      return;
    }
    try {
      setLetter(await api.letters.open(code));
    } catch (error) {
      setFailure(explain(error));
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const answer = String(new FormData(event.currentTarget).get('answer'));
    setBusy(true);
    setAnswerFailure(null);
    try {
      setLetter(await api.letters.answer(codeInAddress(), answer));
    } catch (error) {
      setAnswerFailure(explain(error));
    } finally {
      setBusy(false);
    }
  };

  if (!letter) {
    return (
      <Container className="py-16">
        <h1 className="mb-8 font-display text-3xl font-semibold sm:text-4xl">{text({ en: 'A decision about you', fr: 'Une décision vous concernant' })}</h1>
        {failure ? <Failure message={text(failure)} onRetry={failure === NO_CODE ? undefined : load} /> : <Rows count={4} />}
      </Container>
    );
  }

  const day = (value: string) => new Date(value).toLocaleDateString(locale, { dateStyle: 'long' });
  const employer = letter.workspace_name ?? text({ en: 'the employer', fr: 'l’employeur' });

  return (
    <Container className="py-16">
      <p className="text-lg text-site-muted">
        {letter.candidate_name}, {letter.job_title}
        {letter.workspace_name && `, ${letter.workspace_name}`}
      </p>
      <h1 className="mt-2 max-w-3xl font-display text-3xl font-semibold leading-tight sm:text-4xl">{text(OUTCOME[letter.outcome])}</h1>
      <p className="mt-3 text-lg text-site-muted">
        {text({
          en: `${letter.decided_by_name} made this decision on ${day(letter.decided_at)}.`,
          fr: `${letter.decided_by_name} a pris cette décision le ${day(letter.decided_at)}.`,
        })}
      </p>
      {letter.replaced && (
        <p role="status" className="mt-6 max-w-3xl rounded-md border border-site-muted/60 bg-site-panel p-4">
          {text({ en: 'A newer decision was recorded since. Ask the employer about it.', fr: 'Une décision plus récente a été enregistrée depuis. Renseignez-vous auprès de l’employeur.' })}
        </p>
      )}

      <section aria-labelledby="reason-title" className="mt-12 max-w-3xl">
        <h2 id="reason-title" className="text-xl font-semibold">{text({ en: 'The reason', fr: 'La raison' })}</h2>
        <p className="mt-3 whitespace-pre-wrap break-words font-voice text-2xl leading-snug">{letter.reason}</p>
        <p className="mt-3 text-site-muted">{text({ en: 'This is the reason as it was recorded, word for word.', fr: 'C’est la raison telle qu’elle a été enregistrée, mot pour mot.' })}</p>
      </section>

      {letter.criteria.length > 0 && (
        <section aria-labelledby="evidence-title" className="mt-12 max-w-3xl">
          <h2 id="evidence-title" className="text-xl font-semibold">{text({ en: 'What the job needed, and what was written down', fr: 'Ce que demandait le poste, et ce qui a été noté' })}</h2>
          <dl className="mt-4 border-t border-site-line">
            {letter.criteria.map((row) => (
              <div key={row.criterion} className="border-b border-site-line py-4">
                <dt className="font-semibold">{row.criterion}</dt>
                {row.evidence.length === 0 && <dd className="mt-1 text-site-muted">{text({ en: 'Nobody wrote anything about this.', fr: 'Personne n’a rien noté à ce sujet.' })}</dd>}
                {row.evidence.map((item, index) => (
                  <dd key={index} className="mt-2">
                    {item.excerpt && <span className="block break-words font-voice text-xl leading-snug">{item.excerpt}</span>}
                    <span className="text-[0.95rem] text-site-muted">
                      {text(SOURCE[item.source])}, {item.supports ? text({ en: 'in your favour', fr: 'en votre faveur' }) : text({ en: 'against', fr: 'en votre défaveur' })}
                      {!item.excerpt && text({ en: '. The text is not shown, because it comes from another person.', fr: '. Le texte n’est pas montré, car il vient d’une autre personne.' })}
                    </span>
                  </dd>
                ))}
              </div>
            ))}
          </dl>
        </section>
      )}

      <section aria-labelledby="answer-title" className="mt-12 max-w-3xl">
        <h2 id="answer-title" className="text-xl font-semibold">{text({ en: 'Your answer', fr: 'Votre réponse' })}</h2>
        {letter.answer ? (
          <>
            <p className="mt-3 whitespace-pre-wrap break-words font-voice text-xl leading-snug">{letter.answer}</p>
            <p className="mt-2 text-site-muted">{text({ en: `Sent on ${day(letter.answered_at!)}.`, fr: `Envoyée le ${day(letter.answered_at!)}.` })}</p>
            {letter.reply ? (
              <div className="mt-8 border-s-2 border-site-accent ps-5">
                <h3 className="font-semibold">{text({ en: `${letter.replied_by_name} replied on ${day(letter.replied_at!)}`, fr: `${letter.replied_by_name} a répondu le ${day(letter.replied_at!)}` })}</h3>
                <p className="mt-2 whitespace-pre-wrap break-words font-voice text-xl leading-snug">{letter.reply}</p>
              </div>
            ) : (
              <p role="status" className="mt-6">
                {text({ en: `If someone replies, you can read it here until ${day(letter.expires_at)}. Keep the link: AIROS does not send you a message.`, fr: `Si quelqu’un vous répond, vous le lirez ici jusqu’au ${day(letter.expires_at)}. Gardez le lien : AIROS ne vous envoie pas de message.` })}
              </p>
            )}
          </>
        ) : (
          <form onSubmit={submit} className="mt-3 space-y-5">
            <Field
              label={text({ en: 'What is wrong or missing?', fr: 'Qu’est-ce qui est faux ou manquant ?' })}
              hint={text({ en: `At least 20 characters. People at ${employer} read it. You can answer once.`, fr: `Au moins 20 caractères. Des personnes chez ${employer} la lisent. Vous pouvez répondre une fois.` })}
            >
              <textarea name="answer" required minLength={20} maxLength={4000} rows={6} className={`${FIELD} font-voice text-lg`} />
            </Field>
            <p className="text-site-muted">{text({ en: 'An answer does not change the decision by itself. Only a person can do that, with a new recorded reason.', fr: 'Une réponse ne change pas la décision à elle seule. Seule une personne peut le faire, avec une nouvelle raison enregistrée.' })}</p>
            {answerFailure && <Failure message={text(answerFailure)} />}
            <button type="submit" disabled={busy} className={PRIMARY}>
              {text({ en: 'Send my answer', fr: 'Envoyer ma réponse' })}
            </button>
          </form>
        )}
      </section>
      <p className="mt-16 max-w-3xl border-t border-site-line pt-6 text-site-muted">
        {text({ en: 'No AI model made this decision. Anyone who has this link can read this page.', fr: 'Aucun modèle d’IA n’a pris cette décision. Toute personne qui a ce lien peut lire cette page.' })}
      </p>
    </Container>
  );
}
