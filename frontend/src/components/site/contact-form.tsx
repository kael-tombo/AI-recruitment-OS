'use client';

import { useState } from 'react';
import { useText } from '@/hooks/use-text';
import type { Text } from '@/lib/registry';
import { api, type ContactIntent } from '@/services/api/client';
import { Container, PageIntro } from './ui';

const INTENTS: { value: ContactIntent; label: Text }[] = [
  { value: 'pilot', label: { en: 'A pilot for my organisation', fr: 'Un pilote pour mon organisation' } },
  { value: 'product', label: { en: 'A question about a product', fr: 'Une question sur un produit' } },
  { value: 'privacy', label: { en: 'My personal data', fr: 'Mes données personnelles' } },
  { value: 'security', label: { en: 'A security problem', fr: 'Un problème de sécurité' } },
  { value: 'other', label: { en: 'Something else', fr: 'Autre chose' } },
];

const FIELD =
  'mt-2 block min-h-12 w-full rounded-md border border-site-muted bg-site-page px-3.5 py-2.5 text-base font-normal text-site-text focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-site-accent';

const FAILURE: Record<number | 'other', Text> = {
  429: { en: 'You have sent several messages. Wait a minute and try again.', fr: 'Vous avez envoyé plusieurs messages. Patientez une minute puis réessayez.' },
  422: { en: 'Check your email address, and write at least 10 characters.', fr: 'Vérifiez votre adresse e-mail et écrivez au moins 10 caractères.' },
  other: { en: 'Your message was not saved. Your text is still here; try again in a moment.', fr: 'Votre message n’a pas été enregistré. Votre texte est toujours là ; réessayez dans un instant.' },
};

export function ContactForm({ intent }: { intent?: string }) {
  const text = useText();
  const [state, setState] = useState<'idle' | 'sending' | 'sent'>('idle');
  const [failure, setFailure] = useState<Text | null>(null);
  const initial = INTENTS.find((item) => item.value === intent)?.value ?? 'other';

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const read = (name: string) => String(form.get(name) ?? '').trim();
    setState('sending');
    setFailure(null);
    try {
      await api.contact.send({
        name: read('name'),
        email: read('email'),
        organization: read('organization') || undefined,
        intent: read('intent') as ContactIntent,
        message: read('message'),
      });
      setState('sent');
    } catch (cause) {
      setState('idle');
      setFailure(FAILURE[(cause as { status?: number })?.status ?? 0] ?? FAILURE.other);
    }
  }

  return (
    <>
      <PageIntro
        title={text({ en: 'Tell us what you are trying to fix.', fr: 'Dites-nous ce que vous voulez résoudre.' })}
        lead={text({ en: 'Your message goes to the AIROS team. No AI answers it.', fr: 'Votre message arrive à l’équipe AIROS. Aucune IA n’y répond.' })}
      />
      <Container className="pb-24">
        <div className="border-t border-site-line pt-10">
          {state === 'sent' ? (
            <div role="status" className="max-w-2xl">
              <h2 className="font-display text-2xl font-semibold">{text({ en: 'Your message is saved.', fr: 'Votre message est enregistré.' })}</h2>
              <p className="mt-3 text-lg text-site-muted">
                {text({
                  en: 'We will answer at the address you gave. You will not receive an automatic confirmation.',
                  fr: 'Nous répondrons à l’adresse indiquée. Vous ne recevrez pas de confirmation automatique.',
                })}
              </p>
            </div>
          ) : (
            <form onSubmit={submit} className="grid max-w-2xl gap-6 sm:grid-cols-2">
              <label className="font-semibold">
                {text({ en: 'Name', fr: 'Nom' })}
                <input name="name" required maxLength={120} autoComplete="name" className={FIELD} />
              </label>
              <label className="font-semibold">
                {text({ en: 'Email', fr: 'E-mail' })}
                <input name="email" type="email" required autoComplete="email" className={FIELD} />
              </label>
              <label className="font-semibold sm:col-span-2">
                {text({ en: 'Organisation (optional)', fr: 'Organisation (facultatif)' })}
                <input name="organization" maxLength={160} autoComplete="organization" className={FIELD} />
              </label>
              <label className="font-semibold sm:col-span-2">
                {text({ en: 'What is it about?', fr: 'De quoi s’agit-il ?' })}
                <select name="intent" defaultValue={initial} className={FIELD}>
                  {INTENTS.map((item) => (
                    <option key={item.value} value={item.value}>
                      {text(item.label)}
                    </option>
                  ))}
                </select>
              </label>
              <label className="font-semibold sm:col-span-2">
                Message
                <textarea name="message" required minLength={10} maxLength={4000} rows={6} className={FIELD} />
              </label>
              <p className="text-sm leading-relaxed text-site-muted sm:col-span-2">
                {text({
                  en: 'We keep what you type here to answer you. Please leave out resumes and details about other people. You can ask us to erase your message.',
                  fr: 'Nous gardons ce que vous écrivez ici pour vous répondre. N’y mettez ni CV ni information sur une autre personne. Vous pouvez demander l’effacement de votre message.',
                })}
              </p>
              {failure && (
                <p role="alert" className="font-medium text-red-700 dark:text-red-300 sm:col-span-2">
                  {text(failure)}
                </p>
              )}
              <div className="sm:col-span-2">
                <button
                  type="submit"
                  disabled={state === 'sending'}
                  className="inline-flex min-h-12 items-center rounded-md bg-airos-navy px-6 font-semibold text-white hover:bg-airos-teal focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-site-accent disabled:opacity-60 dark:bg-site-accent dark:text-site-onaccent dark:hover:bg-white"
                >
                  {state === 'sending' ? text({ en: 'Sending…', fr: 'Envoi…' }) : text({ en: 'Send message', fr: 'Envoyer' })}
                </button>
              </div>
            </form>
          )}
        </div>
      </Container>
    </>
  );
}
