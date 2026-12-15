'use client';

import { pick, type Text } from '@/lib/registry';
import { useLocaleStore } from '@/stores/locale-choice';

/** Returns a function that reads an { en, fr } text in the current language. */
export function useText() {
  const locale = useLocaleStore((state) => state.locale);
  return (text: Text) => pick(text, locale);
}
