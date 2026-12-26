'use client';

import Link from 'next/link';
import { useText } from '@/hooks/use-text';
import { navFor } from '@/lib/registry';
import { FOCUS, PageTitle } from './ui';

/** An operator has no workspace of their own, so there is no review queue to show. */
export function OperatorHome() {
  const text = useText();
  return (
    <>
      <PageTitle>{text({ en: 'Operations', fr: 'Exploitation' })}</PageTitle>
      <ul className="max-w-2xl border-t border-site-line">
        {navFor('super_admin')
          .flatMap((group) => group.items)
          .filter((item) => item.route !== '/dashboard')
          .map((item) => (
            <li key={item.id} className="border-b border-site-line">
              <Link href={item.route} className={`flex min-h-14 items-center text-lg font-semibold hover:text-site-accent ${FOCUS}`}>
                {text(item.name)}
              </Link>
            </li>
          ))}
      </ul>
    </>
  );
}
