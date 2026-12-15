'use client';

import { useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { Check } from 'lucide-react';
import { Failure, Field, Submit, TOO_MANY, failureFor } from '@/components/auth/form';
import { useText } from '@/hooks/use-text';
import type { Text } from '@/lib/registry';
import { useAuthStore } from '@/stores';

const LINK = 'font-semibold text-site-accent underline-offset-4 hover:underline';

/** Same rules as _validate_password_complexity in the auth service. */
const RULES: { label: Text; test: RegExp }[] = [
  { label: { en: '8 characters or more', fr: '8 caractères ou plus' }, test: /^.{8,}$/ },
  { label: { en: 'an uppercase letter', fr: 'une majuscule' }, test: /[A-Z]/ },
  { label: { en: 'a lowercase letter', fr: 'une minuscule' }, test: /[a-z]/ },
  { label: { en: 'a number', fr: 'un chiffre' }, test: /[0-9]/ },
  { label: { en: 'a symbol such as ! or ?', fr: 'un symbole comme ! ou ?' }, test: /[!@#$%^&*()_+\-=[\]{};':"\\|,.<>/?`~]/ },
];

const FAILURE: Record<number, Text> = {
  409: { en: 'An account with this email already exists. Sign in instead.', fr: 'Un compte existe déjà avec cet e-mail. Connectez-vous.' },
  422: { en: 'Check your email address and password.', fr: 'Vérifiez votre adresse e-mail et votre mot de passe.' },
  429: TOO_MANY,
};

export default function RegisterPage() {
  const text = useText();
  const router = useRouter();
  const register = useAuthStore((state) => state.register);
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<Text | null>(null);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!RULES.every((rule) => rule.test.test(password))) {
      setFailure({ en: 'Your password still needs one of the items listed.', fr: 'Il manque encore un des éléments demandés au mot de passe.' });
      return;
    }
    const form = new FormData(event.currentTarget);
    const read = (name: string) => String(form.get(name) ?? '').trim();
    setBusy(true);
    setFailure(null);
    try {
      await register(read('email'), read('name'), password);
      router.push('/dashboard/my-resume');
    } catch (cause) {
      setFailure(failureFor(cause, FAILURE));
      setBusy(false);
    }
  }

  return (
    <>
      <h1 className="font-display text-4xl font-semibold tracking-tight">{text({ en: 'Create a private account', fr: 'Créer un compte privé' })}</h1>
      <p className="mt-3 leading-relaxed text-site-muted">
        {text({ en: 'For professionals. It is free, and no employer can see it.', fr: 'Pour les professionnels. Il est gratuit et aucun employeur ne peut le voir.' })}
      </p>
      <form onSubmit={submit} className="mt-8 space-y-6">
        <Field id="name" label={text({ en: 'Full name', fr: 'Nom complet' })} required maxLength={255} autoComplete="name" />
        <Field id="email" type="email" label={text({ en: 'Email', fr: 'E-mail' })} required autoComplete="email" />
        <Field
          id="password"
          type="password"
          label={text({ en: 'Password', fr: 'Mot de passe' })}
          required
          maxLength={128}
          autoComplete="new-password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          hint={
            <ul className="grid gap-x-4 gap-y-1 sm:grid-cols-2">
              {RULES.map((rule) => {
                const met = rule.test.test(password);
                return (
                  <li key={rule.label.en} className={`flex items-center gap-2 ${met ? 'font-medium text-site-accent' : ''}`}>
                    {met ? <Check className="h-4 w-4" aria-hidden="true" /> : <span className="mx-1 h-0.5 w-2 bg-site-muted" aria-hidden="true" />}
                    {text(rule.label)}
                    {met && <span className="sr-only">{text({ en: 'done', fr: 'fait' })}</span>}
                  </li>
                );
              })}
            </ul>
          }
        />
        <p className="text-sm leading-relaxed text-site-muted">
          {text({ en: 'We store your name and email. Your password is stored in a form we cannot read back.', fr: 'Nous conservons votre nom et votre e-mail. Votre mot de passe est stocké sous une forme que nous ne pouvons pas relire.' })}{' '}
          <Link href="/trust-center" className={LINK}>
            {text({ en: 'How we handle data', fr: 'Comment nous traitons les données' })}
          </Link>
        </p>
        <Failure message={failure} />
        <Submit busy={busy}>{busy ? text({ en: 'Creating…', fr: 'Création…' }) : text({ en: 'Create account', fr: 'Créer le compte' })}</Submit>
      </form>
      <p className="mt-8 text-site-muted">
        {text({ en: 'Already have an account?', fr: 'Vous avez déjà un compte ?' })}{' '}
        <Link href="/login" className={LINK}>
          {text({ en: 'Sign in', fr: 'Se connecter' })}
        </Link>
      </p>
      <p className="mt-2 text-site-muted">
        {text({ en: 'Hiring? Employer accounts are opened by hand.', fr: 'Vous recrutez ? Les comptes employeur sont ouverts à la main.' })}{' '}
        <Link href="/contact?intent=pilot" className={LINK}>
          {text({ en: 'Ask for a pilot', fr: 'Demander un pilote' })}
        </Link>
      </p>
    </>
  );
}
