'use client';

import type { ReactNode } from 'react';
import { usePathname } from 'next/navigation';
import { Unavailable } from '@/components/ui/unavailable';
import { useText } from '@/hooks/use-text';
import { isOpenScreen } from '@/lib/registry';

/** A screen outside the product registry is unfinished, so people are told that instead of being shown it. */
export function OpenScreens({ children }: { children: ReactNode }) {
  const text = useText();
  if (isOpenScreen(usePathname())) return children;
  return (
    <>
      <h1 className="sr-only">{text({ en: 'Not available yet', fr: 'Pas encore disponible' })}</h1>
      <Unavailable
        title={text({ en: 'Not available yet', fr: 'Pas encore disponible' })}
        description={text({
          en: 'This screen is not finished, so it is switched off.',
          fr: 'Cet écran n’est pas terminé : il est désactivé.',
        })}
      />
    </>
  );
}
