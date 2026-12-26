'use client';

import { useState, type InputHTMLAttributes, type ReactNode } from 'react';
import { useText } from '@/hooks/use-text';
import type { Text } from '@/lib/registry';

const INPUT =
  'block min-h-12 w-full rounded-md border border-site-muted bg-site-page px-3.5 py-2.5 text-base text-site-text focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-site-accent';

type FieldProps = InputHTMLAttributes<HTMLInputElement> & { id: string; label: string; hint?: ReactNode };

export function Field({ label, hint, id, type, ...input }: FieldProps) {
  const text = useText();
  const [visible, setVisible] = useState(false);
  const secret = type === 'password';
  return (
    <div>
      <div className="mb-2 flex items-baseline justify-between">
        <label htmlFor={id} className="font-semibold">
          {label}
        </label>
        {secret && (
          <button
            type="button"
            aria-pressed={visible}
            onClick={() => setVisible(!visible)}
            className="-my-2 min-h-9 px-1 text-sm font-semibold text-site-accent underline-offset-4 hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-site-accent"
          >
            {visible ? text({ en: 'Hide password', fr: 'Masquer le mot de passe' }) : text({ en: 'Show password', fr: 'Afficher le mot de passe' })}
          </button>
        )}
      </div>
      <input id={id} name={id} type={secret && visible ? 'text' : type} className={INPUT} aria-describedby={hint ? `${id}-hint` : undefined} {...input} />
      {hint && (
        <div id={`${id}-hint`} className="mt-2 text-sm leading-relaxed text-site-muted">
          {hint}
        </div>
      )}
    </div>
  );
}

export function Submit({ busy, children }: { busy: boolean; children: ReactNode }) {
  return (
    <button
      type="submit"
      disabled={busy}
      className="inline-flex min-h-12 w-full items-center justify-center rounded-md bg-airos-navy px-6 font-semibold text-white hover:bg-airos-teal focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-site-accent disabled:opacity-60 dark:bg-site-accent dark:text-site-onaccent dark:hover:bg-white"
    >
      {children}
    </button>
  );
}

export function Failure({ message }: { message: Text | null }) {
  const text = useText();
  return message ? (
    <p role="alert" className="font-medium text-red-700 dark:text-red-300">
      {text(message)}
    </p>
  ) : null;
}

const UNREACHABLE: Text = { en: 'AIROS cannot be reached right now. Try again in a moment.', fr: 'AIROS est injoignable pour le moment. Réessayez dans un instant.' };

const SUSPENDED: Text = { en: 'Your workspace is suspended. Write to us to open it again.', fr: 'Votre espace de travail est suspendu. Écrivez-nous pour le rouvrir.' };

/** Picks the message for an API status; anything unexpected is our fault, not the visitor's. */
export const failureFor = (cause: unknown, known: Record<number, Text>): Text => {
  const { status = 0, code } = (cause ?? {}) as { status?: number; code?: string };
  return code === 'workspace_suspended' ? SUSPENDED : (known[status] ?? UNREACHABLE);
};

export const TOO_MANY: Text = { en: 'Too many attempts. Wait a minute and try again.', fr: 'Trop de tentatives. Patientez une minute puis réessayez.' };
