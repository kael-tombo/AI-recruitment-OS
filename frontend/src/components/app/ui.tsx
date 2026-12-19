'use client';

import Link from 'next/link';
import type { ReactNode } from 'react';
import { useText } from '@/hooks/use-text';
import { cn } from '@/lib/utils';

export const FOCUS = 'focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-site-accent';
export const FIELD =
  'w-full rounded-md border border-site-muted/60 bg-site-page px-3 py-2 text-base text-site-text placeholder:text-site-muted focus:border-site-accent focus:outline focus:outline-1 focus:outline-site-accent disabled:opacity-60';
export const PRIMARY = `inline-flex min-h-11 items-center justify-center gap-2 rounded-md bg-site-accent px-4 font-semibold text-site-onaccent hover:opacity-90 disabled:opacity-50 ${FOCUS}`;
export const SECONDARY = `inline-flex min-h-11 items-center justify-center gap-2 rounded-md border border-site-muted/60 px-4 font-semibold text-site-text hover:bg-site-panel disabled:opacity-50 ${FOCUS}`;
export const LINK = `font-semibold text-site-accent underline-offset-4 hover:underline ${FOCUS}`;

export function PageTitle({ children, lead, back, actions }: { children: ReactNode; lead?: ReactNode; back?: { href: string; label: string }; actions?: ReactNode }) {
  return (
    <div className="mb-8 flex flex-wrap items-end justify-between gap-x-8 gap-y-4">
      <div className="min-w-0 max-w-3xl">
        {back && (
          <Link href={back.href} className={`mb-3 inline-flex min-h-8 items-center text-[0.95rem] ${LINK}`}>
            {back.label}
          </Link>
        )}
        <h1 className="break-words text-3xl font-semibold leading-tight tracking-tight sm:text-4xl">{children}</h1>
        {lead && <p className="mt-2 text-lg text-site-muted">{lead}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-3">{actions}</div>}
    </div>
  );
}

export function Field({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) {
  return (
    <label className="block">
      <span className="font-semibold">{label}</span>
      {hint && <span className="mt-0.5 block text-[0.95rem] text-site-muted">{hint}</span>}
      <span className="mt-1.5 block">{children}</span>
    </label>
  );
}

export function Failure({ message, onRetry }: { message: string; onRetry?: () => void }) {
  const text = useText();
  return (
    <div role="alert" className="flex flex-wrap items-center gap-4 rounded-md border border-danger-600 p-4">
      <p className="min-w-0 flex-1">{message}</p>
      {onRetry && (
        <button type="button" onClick={onRetry} className={SECONDARY}>
          {text({ en: 'Try again', fr: 'Réessayer' })}
        </button>
      )}
    </div>
  );
}

export function Rows({ count = 5 }: { count?: number }) {
  return (
    <div aria-hidden="true" className="border-t border-site-line">
      {Array.from({ length: count }, (_, i) => (
        <div key={i} className="flex h-16 items-center border-b border-site-line">
          <span className="h-3 animate-pulse rounded bg-site-line" style={{ width: `${30 + ((i * 17) % 35)}%` }} />
        </div>
      ))}
    </div>
  );
}

/** One mark per criterion: filled when someone wrote evidence for it, a ring when nobody did. */
export function Coverage({ shown, total, className }: { shown: number; total: number; className?: string }) {
  const text = useText();
  if (total === 0) {
    return <span className={cn('text-[0.95rem] text-site-muted', className)}>{text({ en: 'No criteria set', fr: 'Aucun critère défini' })}</span>;
  }
  return (
    <span className={cn('inline-flex items-center gap-2.5 whitespace-nowrap text-[0.95rem] text-site-muted', className)}>
      <span className="inline-flex gap-1" aria-hidden="true">
        {Array.from({ length: Math.min(total, 8) }, (_, i) => (
          <span key={i} className={cn('h-2 w-2 rounded-full border-2', i < shown ? 'border-site-accent bg-site-accent' : 'border-site-muted')} />
        ))}
      </span>
      {text({ en: `${shown} of ${total} shown`, fr: `${shown} sur ${total} ${shown > 1 ? 'montrés' : 'montré'}` })}
    </span>
  );
}

export const errorText = (error: unknown) => (error instanceof Error ? error.message : String(error));
