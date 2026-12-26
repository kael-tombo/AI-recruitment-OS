'use client';

// The chosen language, without the app dictionaries (about 900 kB of JSON).
// Public and sign-in pages import this file; app pages import locale-store.
import { create } from 'zustand';
import { persist, createJSONStorage } from 'zustand/middleware';
import { setDirection } from '@/utils/rtl';

export type Locale = 'en' | 'fr' | 'es' | 'ar' | 'he';

export const LOCALE_META: Record<Locale, { label: string; native: string; flag: string }> = {
  en: { label: 'English', native: 'English', flag: '🇺🇸' },
  fr: { label: 'French', native: 'Français', flag: '🇫🇷' },
  es: { label: 'Spanish', native: 'Español', flag: '🇪🇸' },
  ar: { label: 'Arabic', native: 'العربية', flag: '🇸🇦' },
  he: { label: 'Hebrew', native: 'עברית', flag: '🇮🇱' },
};

interface LocaleState {
  locale: Locale;
  setLocale: (locale: Locale) => void;
}

export const useLocaleStore = create<LocaleState>()(
  persist(
    (set) => ({
      locale: 'en',
      setLocale: (locale) => {
        set({ locale });
        if (typeof document !== 'undefined') {
          document.documentElement.lang = locale;
          setDirection(locale);
        }
      },
    }),
    {
      name: 'airos_locale',
      storage: createJSONStorage(() => {
        if (typeof window === 'undefined') {
          return { getItem: () => null, setItem: () => {}, removeItem: () => {} };
        }
        return localStorage;
      }),
    }
  )
);
