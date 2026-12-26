'use client';

import Link from 'next/link';
import { CircleSlash } from 'lucide-react';
import { useText } from '@/hooks/use-text';

/**
 * Shown when the API answers 501 `capability_withheld`.
 *
 * This is not an error. The capability has no real implementation yet, so the
 * screen must not show a figure, a zero or a score. It says so and points to
 * the public availability list.
 */
export function Unavailable({
  title,
  description,
  capability,
  className = '',
}: {
  title?: string;
  description?: string;
  capability?: string;
  className?: string;
}) {
  const text = useText();
  return (
    <div
      role="status"
      className={`rounded-2xl border border-dashed border-gray-300 bg-white px-6 py-12 text-center dark:border-surface-700 dark:bg-surface-900 ${className}`}
    >
      <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-gray-100 text-gray-500 dark:bg-surface-800 dark:text-gray-400">
        <CircleSlash className="h-5 w-5" aria-hidden="true" />
      </div>
      <h2 className="mt-4 text-base font-semibold text-gray-900 dark:text-white">{title ?? text({ en: 'Not available yet', fr: 'Pas encore disponible' })}</h2>
      <p className="mx-auto mt-2 max-w-md text-sm text-gray-600 dark:text-gray-300">
        {description ??
          text({
            en: 'AIROS does not have a verified implementation for this capability. It shows nothing rather than a number it cannot support.',
            fr: 'AIROS n’a pas encore de version vérifiée de cette fonction. Il n’affiche rien plutôt qu’un chiffre qu’il ne peut pas justifier.',
          })}
      </p>
      {capability && (
        <p className="mt-2 text-xs text-gray-500 dark:text-gray-400">
          Capability: <code className="rounded bg-gray-100 px-1 py-0.5 dark:bg-surface-800">{capability}</code>
        </p>
      )}
      <Link
        href="/#products"
        className="mt-5 inline-flex h-9 items-center rounded-lg border border-gray-300 bg-white px-3.5 text-sm font-medium text-gray-700 hover:bg-gray-50 dark:border-surface-700 dark:bg-surface-800 dark:text-gray-200 dark:hover:bg-surface-700"
      >
        {text({ en: 'What is available today', fr: 'Ce qui est disponible aujourd’hui' })}
      </Link>
    </div>
  );
}
