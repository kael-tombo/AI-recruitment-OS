'use client';

import { useText } from '@/hooks/use-text';

export function SkipLink() {
  const text = useText();
  return (
    <a
      href="#content"
      className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-3 focus:z-50 focus:rounded-md focus:bg-site-text focus:px-4 focus:py-3 focus:font-semibold focus:text-site-page"
    >
      {text({ en: 'Skip to content', fr: 'Aller au contenu' })}
    </a>
  );
}
