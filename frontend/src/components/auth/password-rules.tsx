'use client';

import { Check } from 'lucide-react';
import { useText } from '@/hooks/use-text';
import type { Text } from '@/lib/registry';

/** Same rules as _validate_password_complexity in the auth service. */
const RULES: { label: Text; test: RegExp }[] = [
  { label: { en: '8 characters or more', fr: '8 caractères ou plus' }, test: /^.{8,}$/ },
  { label: { en: 'an uppercase letter', fr: 'une majuscule' }, test: /[A-Z]/ },
  { label: { en: 'a lowercase letter', fr: 'une minuscule' }, test: /[a-z]/ },
  { label: { en: 'a number', fr: 'un chiffre' }, test: /[0-9]/ },
  { label: { en: 'a symbol such as ! or ?', fr: 'un symbole comme ! ou ?' }, test: /[!@#$%^&*()_+\-=[\]{};':"\\|,.<>/?`~]/ },
];

export const meetsRules = (password: string) => RULES.every((rule) => rule.test.test(password));

/** What a password needs, ticked off while the person types. */
export function PasswordRules({ value }: { value: string }) {
  const text = useText();
  return (
    <ul className="grid gap-x-4 gap-y-1 sm:grid-cols-2">
      {RULES.map((rule) => {
        const met = rule.test.test(value);
        return (
          <li key={rule.label.en} className={`flex items-center gap-2 ${met ? 'font-medium text-site-accent' : ''}`}>
            {met ? <Check className="h-4 w-4" aria-hidden="true" /> : <span className="mx-1 h-0.5 w-2 bg-site-muted" aria-hidden="true" />}
            {text(rule.label)}
            {met && <span className="sr-only">{text({ en: 'done', fr: 'fait' })}</span>}
          </li>
        );
      })}
    </ul>
  );
}
