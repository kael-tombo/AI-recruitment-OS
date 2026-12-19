'use client';

import { useRef, useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { ChevronDown, LogOut, Settings } from 'lucide-react';
import { useClickOutside } from '@/hooks';
import { useMe } from '@/hooks/use-me';
import { useText } from '@/hooks/use-text';
import type { Text } from '@/lib/registry';
import { useAuthStore } from '@/stores';

const ROLE: Record<string, Text> = {
  candidate: { en: 'Candidate', fr: 'Candidat' },
  recruiter: { en: 'Recruiter', fr: 'Recruteur' },
  hiring_manager: { en: 'Hiring manager', fr: 'Responsable du recrutement' },
  interviewer: { en: 'Interviewer', fr: 'Intervieweur' },
  tenant_admin: { en: 'Workspace admin', fr: 'Admin de l’espace' },
  super_admin: { en: 'AIROS operator', fr: 'Opérateur AIROS' },
};

const ITEM = 'flex min-h-11 w-full items-center gap-3 rounded-md px-3 text-left font-medium hover:bg-site-panel focus-visible:outline focus-visible:outline-2 focus-visible:outline-site-accent';

export function UserMenu() {
  const text = useText();
  const me = useMe();
  const router = useRouter();
  const logout = useAuthStore((state) => state.logout);
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  const button = useRef<HTMLButtonElement>(null);
  useClickOutside(ref, () => setOpen(false));

  const initials = (me?.full_name ?? '').split(/\s+/).map((part) => part[0]).join('').slice(0, 2).toUpperCase();

  return (
    <div
      ref={ref}
      className="relative"
      onKeyDown={(event) => {
        if (event.key !== 'Escape' || !open) return;
        setOpen(false);
        button.current?.focus();
      }}
    >
      <button
        ref={button}
        type="button"
        onClick={() => setOpen(!open)}
        aria-expanded={open}
        aria-label={text({ en: 'Your account', fr: 'Votre compte' })}
        className="flex min-h-11 items-center gap-1 rounded-md px-1 focus-visible:outline focus-visible:outline-2 focus-visible:outline-site-accent"
      >
        <span className="flex h-9 w-9 items-center justify-center rounded-full bg-airos-navy text-sm font-semibold text-white dark:bg-site-accent dark:text-site-onaccent">{initials}</span>
        <ChevronDown className="h-4 w-4 text-site-muted" aria-hidden="true" />
      </button>
      {open && me && (
        <div className="absolute right-0 top-full z-50 mt-1 w-64 rounded-lg border border-site-line bg-site-page p-2 shadow-elevation-3">
          <div className="border-b border-site-line px-3 pb-3 pt-2">
            <p className="truncate font-semibold">{me.full_name}</p>
            <p className="truncate text-sm text-site-muted">{me.email}</p>
            <p className="mt-1 text-sm text-site-muted">{ROLE[me.role] ? text(ROLE[me.role]) : me.role}</p>
          </div>
          <div className="pt-2">
            <Link href="/dashboard/settings" onClick={() => setOpen(false)} className={ITEM}>
              <Settings className="h-4 w-4 text-site-muted" aria-hidden="true" />
              {text({ en: 'Settings', fr: 'Paramètres' })}
            </Link>
            <button
              type="button"
              className={ITEM}
              onClick={async () => {
                await logout();
                router.push('/login');
              }}
            >
              <LogOut className="h-4 w-4 text-site-muted" aria-hidden="true" />
              {text({ en: 'Sign out', fr: 'Se déconnecter' })}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
