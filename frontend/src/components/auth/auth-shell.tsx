'use client';

import Link from 'next/link';
import { BrandMark } from '@/components/brand-mark';
import { LanguageSwitch } from '@/components/site/language-switch';
import { TRUST } from '@/content/site';
import { useText } from '@/hooks/use-text';

/** Says what happens to a person's data before they type any of it. */
export function AuthShell({ children }: { children: React.ReactNode }) {
  const text = useText();
  return (
    <div className="grid min-h-screen lg:grid-cols-[1fr_1.15fr]">
      <aside className="hidden flex-col justify-between bg-airos-navy p-12 text-white dark:bg-site-panel lg:flex">
        <p className="max-w-sm font-display text-4xl font-semibold leading-[1.05] tracking-tight">
          {text({ en: 'Opportunity meets capability.', fr: 'L’opportunité rencontre la compétence.' })}
        </p>
        <dl className="max-w-md divide-y divide-white/25 border-y border-white/25">
          {[TRUST[0], TRUST[3]].map((item) => (
            <div key={item.title.en} className="py-5">
              <dt className="font-semibold">{text(item.title)}</dt>
              <dd className="mt-1 leading-relaxed text-white/80">{text(item.now)}</dd>
            </div>
          ))}
        </dl>
      </aside>
      <div className="flex flex-col px-5 sm:px-10">
        <header className="flex h-16 items-center justify-between">
          <Link href="/" className="flex items-center gap-2.5 rounded focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-site-accent">
            <BrandMark />
            <span className="font-display text-xl font-bold tracking-tight">AIROS</span>
          </Link>
          <LanguageSwitch />
        </header>
        <main className="mx-auto flex w-full max-w-md flex-1 flex-col justify-center py-10">{children}</main>
      </div>
    </div>
  );
}
