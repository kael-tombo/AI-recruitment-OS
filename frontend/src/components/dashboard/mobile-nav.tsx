'use client';

import { useEffect, useRef } from 'react';
import { Menu, X } from 'lucide-react';
import { AppNav } from '@/components/app/nav';
import { BrandMark } from '@/components/brand-mark';
import { ThemeToggle } from '@/components/ui/theme-toggle';
import { useIsDesktop } from '@/hooks/use-media-query';
import { useText } from '@/hooks/use-text';

const FOCUS = 'focus-visible:outline focus-visible:outline-2 focus-visible:outline-site-accent';

/** A native dialog: the browser traps the focus, closes on Escape and returns the focus. */
export function MobileNav() {
  const text = useText();
  const isDesktop = useIsDesktop();
  const dialog = useRef<HTMLDialogElement>(null);
  const close = () => dialog.current?.close();

  // The sidebar takes over at the same width.
  useEffect(() => {
    if (isDesktop) dialog.current?.close();
  }, [isDesktop]);

  return (
    <div className="lg:hidden">
      <button
        type="button"
        onClick={() => dialog.current?.showModal()}
        aria-label={text({ en: 'Open menu', fr: 'Ouvrir le menu' })}
        className={`inline-flex h-11 w-11 items-center justify-center rounded-md ${FOCUS}`}
      >
        <Menu className="h-6 w-6" aria-hidden="true" />
      </button>
      <dialog
        ref={dialog}
        aria-label="Menu"
        onClick={(event) => event.target === dialog.current && close()}
        className="m-0 h-dvh max-h-none w-72 max-w-[85vw] bg-site-panel p-0 text-site-text backdrop:bg-airos-navy/60"
      >
        <div className="flex min-h-full flex-col">
          <div className="flex h-16 items-center justify-between border-b border-site-line px-4">
            <BrandMark />
            <button type="button" onClick={close} aria-label={text({ en: 'Close menu', fr: 'Fermer le menu' })} className={`inline-flex h-11 w-11 items-center justify-center rounded-md ${FOCUS}`}>
              <X className="h-6 w-6" aria-hidden="true" />
            </button>
          </div>
          <nav aria-label={text({ en: 'Main', fr: 'Principale' })} className="flex-1 px-3 py-5">
            <AppNav onNavigate={close} />
          </nav>
          <div className="border-t border-site-line p-4">
            <ThemeToggle />
          </div>
        </div>
      </dialog>
    </div>
  );
}
