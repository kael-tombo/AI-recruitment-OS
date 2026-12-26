'use client';

import { useLocaleStore } from '@/stores/locale-choice';

/** The public site is written in English and French only. */
export function LanguageSwitch() {
  const locale = useLocaleStore((state) => state.locale);
  const setLocale = useLocaleStore((state) => state.setLocale);
  const current = locale === 'fr' ? 'fr' : 'en';
  return (
    <div role="group" aria-label={current === 'fr' ? 'Langue' : 'Language'} className="flex">
      {(['en', 'fr'] as const).map((code) => (
        <button
          key={code}
          type="button"
          lang={code}
          aria-pressed={current === code}
          aria-label={code === 'en' ? 'EN, English' : 'FR, Français'}
          onClick={() => setLocale(code)}
          className={`min-h-11 min-w-10 px-2 text-sm font-semibold focus-visible:outline focus-visible:outline-2 focus-visible:outline-site-accent ${
            current === code ? 'text-site-text underline decoration-2 underline-offset-8' : 'text-site-muted hover:text-site-text'
          }`}
        >
          {code.toUpperCase()}
        </button>
      ))}
    </div>
  );
}
