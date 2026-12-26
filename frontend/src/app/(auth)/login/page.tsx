'use client';

import { Suspense, useState } from 'react';
import Link from 'next/link';
import { useRouter, useSearchParams } from 'next/navigation';
import { Failure, Field, Submit, TOO_MANY, failureFor } from '@/components/auth/form';
import { useText } from '@/hooks/use-text';
import type { Text } from '@/lib/registry';
import { useAuthStore } from '@/stores';

const LINK = 'font-semibold text-site-accent underline-offset-4 hover:underline';

const PASSWORD_FAILURE: Record<number, Text> = {
  401: { en: 'That email and password do not match.', fr: 'Cet e-mail et ce mot de passe ne correspondent pas.' },
  403: { en: 'This account is switched off. Write to us if that is a mistake.', fr: 'Ce compte est désactivé. Écrivez-nous si c’est une erreur.' },
  422: { en: 'Check your email address.', fr: 'Vérifiez votre adresse e-mail.' },
  423: { en: 'Too many wrong passwords. The account is locked for a while.', fr: 'Trop de mots de passe erronés. Le compte est bloqué quelque temps.' },
  429: TOO_MANY,
};
const CODE_FAILURE: Record<number, Text> = {
  400: { en: 'That code is not valid.', fr: 'Ce code n’est pas valide.' },
  401: { en: 'That code is not valid, or it took too long. Try again or start over.', fr: 'Ce code n’est pas valide ou a expiré. Réessayez ou recommencez.' },
  422: { en: 'Enter the full code.', fr: 'Saisissez le code complet.' },
  429: TOO_MANY,
};

/** Only a path inside this site, so a crafted link cannot send a person elsewhere. */
function safePath(next: string | null): string {
  try {
    const url = new URL(next || '/dashboard', window.location.origin);
    // "/.//elsewhere.com" stays on our origin here, but its path alone would not.
    if (url.origin === window.location.origin && !url.pathname.startsWith('//')) return `${url.pathname}${url.search}`;
  } catch {
    /* not a usable address */
  }
  return '/dashboard';
}

function LoginForm() {
  const text = useText();
  const router = useRouter();
  const params = useSearchParams();
  const next = params.get('next');
  const login = useAuthStore((state) => state.login);
  const loginWithCode = useAuthStore((state) => state.loginWithCode);
  const [pendingToken, setPendingToken] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<Text | null>(null);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const read = (name: string) => String(form.get(name) ?? '');
    setBusy(true);
    setFailure(null);
    try {
      if (pendingToken) {
        await loginWithCode(pendingToken, read('code').trim());
      } else {
        const pending = await login(read('email').trim(), read('password'));
        if (pending) {
          setPendingToken(pending);
          return;
        }
      }
      router.push(safePath(next));
    } catch (cause) {
      setFailure(failureFor(cause, pendingToken ? CODE_FAILURE : PASSWORD_FAILURE));
    } finally {
      setBusy(false);
    }
  }

  if (pendingToken) {
    return (
      <>
        <h1 className="font-display text-4xl font-semibold tracking-tight">{text({ en: 'Enter your code', fr: 'Saisissez votre code' })}</h1>
        <form key="code" onSubmit={submit} className="mt-8 space-y-6">
          <Field
            id="code"
            label={text({ en: 'Code', fr: 'Code' })}
            required
            autoFocus
            autoComplete="one-time-code"
            hint={text({ en: 'Six digits from your authenticator app, or one of your backup codes.', fr: 'Six chiffres de votre application d’authentification, ou un de vos codes de secours.' })}
          />
          <Failure message={failure} />
          <Submit busy={busy}>{text({ en: 'Continue', fr: 'Continuer' })}</Submit>
        </form>
        <button
          type="button"
          onClick={() => {
            setPendingToken(null);
            setFailure(null);
          }}
          className={`mt-6 min-h-11 self-start ${LINK}`}
        >
          {text({ en: 'Start over', fr: 'Recommencer' })}
        </button>
      </>
    );
  }

  return (
    <>
      <h1 className="font-display text-4xl font-semibold tracking-tight">{text({ en: 'Sign in', fr: 'Connexion' })}</h1>
      {params.get('password') === 'changed' && (
        <p role="status" className="mt-3 text-site-muted">
          {text({ en: 'Your password is changed. Sign in with the new one.', fr: 'Votre mot de passe est changé. Connectez-vous avec le nouveau.' })}
        </p>
      )}
      {params.get('account') === 'erased' && (
        <p role="status" className="mt-3 text-site-muted">
          {text({ en: 'Your account and its data are erased.', fr: 'Votre compte et ses données sont effacés.' })}
        </p>
      )}
      <form key="password" onSubmit={submit} className="mt-8 space-y-6">
        <Field id="email" type="email" label={text({ en: 'Email', fr: 'E-mail' })} required autoComplete="email" />
        <Field id="password" type="password" label={text({ en: 'Password', fr: 'Mot de passe' })} required autoComplete="current-password" />
        <Failure message={failure} />
        <Submit busy={busy}>{busy ? text({ en: 'Signing in…', fr: 'Connexion…' }) : text({ en: 'Sign in', fr: 'Se connecter' })}</Submit>
      </form>
      <p className="mt-8 text-site-muted">
        {text({ en: 'No account yet?', fr: 'Pas encore de compte ?' })}{' '}
        <Link href="/register" className={LINK}>
          {text({ en: 'Create one', fr: 'Créer un compte' })}
        </Link>
      </p>
      <p className="mt-2 text-site-muted">
        {text({ en: 'Forgot your password? We cannot reset it by email yet.', fr: 'Mot de passe oublié ? Nous ne pouvons pas encore le réinitialiser par e-mail.' })}{' '}
        <Link href="/contact?intent=other" className={LINK}>
          {text({ en: 'Write to us', fr: 'Écrivez-nous' })}
        </Link>
      </p>
    </>
  );
}

export default function LoginPage() {
  return (
    <Suspense fallback={null}>
      <LoginForm />
    </Suspense>
  );
}
