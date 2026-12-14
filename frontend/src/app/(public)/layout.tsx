'use client';

import Link from 'next/link';
import { useState, useEffect } from 'react';
import { Menu, X } from 'lucide-react';
import { useLocaleStore, translate } from '@/stores/locale-store';
import { ThemeToggle } from '@/components/ui/theme-toggle';
import { LanguageToggle } from '@/components/ui/language-toggle';
import { ToastProvider } from '@/components/ui/toast';

/** Original bridge motif: two supports and a span, echoing "opportunity meets capability". */
function BridgeMark({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 32 32"
      className={className}
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      aria-hidden="true"
      focusable="false"
    >
      <path d="M4 23V13" />
      <path d="M28 23V13" />
      <path d="M4 17c5 0 8-5 12-5s7 5 12 5" />
      <path d="M16 12v11" />
    </svg>
  );
}

export default function PublicLayout({ children }: { children: React.ReactNode }) {
  const locale = useLocaleStore((s) => s.locale);
  const t = (key: string, fb?: string) => translate(locale, key, fb);
  const [scrolled, setScrolled] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 12);
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  const navLinks = [
    { label: t('public.nav.products', 'Products'), href: '/#products' },
    { label: t('public.nav.solutions', 'Solutions'), href: '/#how-it-works' },
    { label: t('public.nav.how', 'How it works'), href: '/#how-it-works' },
    { label: t('public.nav.trust', 'Trust'), href: '/#trust' },
    { label: t('public.nav.resources', 'Resources'), href: '/#faq' },
    { label: t('public.nav.jobs', 'Open roles'), href: '/jobs' },
  ];

  return (
    <ToastProvider>
    <div className="min-h-screen flex flex-col bg-white text-gray-900 dark:bg-surface-950 dark:text-gray-100">
      <header
        className={`sticky top-0 z-40 w-full transition-all duration-300 ${
          scrolled
            ? 'border-b border-gray-200 bg-white/90 backdrop-blur-md dark:border-surface-800 dark:bg-surface-950/90'
            : 'border-b border-transparent bg-white/60 backdrop-blur-sm dark:bg-surface-950/60'
        }`}
      >
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <Link
            href="/"
            className="flex items-center gap-2.5 group"
            aria-label={t('common.appName', 'AIROS — Talent & Work Intelligence')}
          >
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-airos-navy text-white">
              <BridgeMark className="h-5 w-5" />
            </div>
            <div className="flex flex-col leading-none">
              <span className="text-lg font-bold tracking-tight text-airos-navy dark:text-white">AIROS</span>
              <span className="hidden sm:block text-[10px] uppercase tracking-widest text-airos-slate">
                {t('public.nav.tagline', 'Talent & Work Intelligence')}
              </span>
            </div>
          </Link>

          <nav className="hidden md:flex items-center gap-7" aria-label="Primary">
            {navLinks.map((link) => (
              <Link
                key={link.href}
                href={link.href}
                className="text-sm font-medium text-gray-600 hover:text-gray-900 dark:text-gray-300 dark:hover:text-white transition-colors"
              >
                {link.label}
              </Link>
            ))}
          </nav>

          <div className="hidden md:flex items-center gap-2">
            <LanguageToggle />
            <ThemeToggle />
            <Link
              href="/login"
              className="inline-flex h-9 items-center rounded-lg border border-gray-200 bg-white px-3.5 text-sm font-medium text-gray-700 hover:bg-gray-50 dark:border-surface-700 dark:bg-surface-800 dark:text-gray-200 dark:hover:bg-surface-700 transition-colors"
            >
              {t('public.nav.login', 'Sign in')}
            </Link>
            <Link
              href="/contact"
              className="inline-flex h-9 items-center rounded-lg bg-airos-navy px-3.5 text-sm font-semibold text-white transition-colors hover:bg-airos-teal"
            >
              {t('public.nav.demo', 'Book a demo')}
            </Link>
          </div>

          <button
            type="button"
            className="md:hidden inline-flex h-10 w-10 items-center justify-center rounded-lg text-gray-700 hover:bg-gray-100 dark:text-gray-200 dark:hover:bg-surface-800"
            onClick={() => setMobileOpen((o) => !o)}
            aria-expanded={mobileOpen}
            aria-label={mobileOpen ? 'Close menu' : 'Open menu'}
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>

        {mobileOpen && (
          <div className="md:hidden border-t border-gray-200 dark:border-surface-800 bg-white dark:bg-surface-950">
            <div className="space-y-1 px-4 py-3">
              {navLinks.map((link) => (
                <Link
                  key={link.href}
                  href={link.href}
                  className="block rounded-lg px-3 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50 dark:text-gray-200 dark:hover:bg-surface-800"
                  onClick={() => setMobileOpen(false)}
                >
                  {link.label}
                </Link>
              ))}
              <div className="flex items-center gap-2 pt-3 border-t border-gray-200 dark:border-surface-800">
                <LanguageToggle />
                <ThemeToggle />
              </div>
              <Link
                href="/login"
                className="mt-2 block rounded-lg border border-gray-200 px-3 py-2 text-center text-sm font-medium text-gray-700 dark:border-surface-700 dark:text-gray-200"
                onClick={() => setMobileOpen(false)}
              >
                {t('public.nav.login', 'Sign in')}
              </Link>
              <Link
                href="/contact"
                className="block rounded-lg bg-airos-navy px-3 py-2 text-center text-sm font-semibold text-white"
                onClick={() => setMobileOpen(false)}
              >
                {t('public.nav.demo', 'Book a demo')}
              </Link>
            </div>
          </div>
        )}
      </header>

      <main className="flex-1">{children}</main>

      <footer className="border-t border-gray-200 bg-gray-50 dark:border-surface-800 dark:bg-surface-900">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 py-12">
          <div className="grid grid-cols-2 gap-8 md:grid-cols-5">
            <div className="col-span-2">
              <Link href="/" className="flex items-center gap-2.5">
                <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-airos-navy text-white">
                  <BridgeMark className="h-5 w-5" />
                </div>
                <span className="text-lg font-bold">AIROS</span>
              </Link>
              <p className="mt-3 max-w-sm text-sm text-gray-500 dark:text-gray-400">
                {t(
                  'public.footer.tagline',
                  'Evidence-first talent and work intelligence. Opportunity meets capability.',
                )}
              </p>
            </div>
            <div>
              <h4 className="text-sm font-semibold text-gray-900 dark:text-white">
                {t('public.footer.product', 'Product')}
              </h4>
              <ul className="mt-3 space-y-2 text-sm text-gray-500 dark:text-gray-400">
                <li>
                  <Link href="/#features" className="hover:text-gray-900 dark:hover:text-white">
                    {t('public.footer.links.features', 'Features')}
                  </Link>
                </li>
                <li>
                  <Link href="/pricing" className="hover:text-gray-900 dark:hover:text-white">
                    {t('public.footer.links.pricing', 'Pricing')}
                  </Link>
                </li>
                <li>
                  <Link href="/#products" className="hover:text-gray-900 dark:hover:text-white">
                    {t('public.footer.links.status', 'Product status')}
                  </Link>
                </li>
                <li>
                  <Link href="/#faq" className="hover:text-gray-900 dark:hover:text-white">
                    {t('public.footer.links.faq', 'FAQ')}
                  </Link>
                </li>
              </ul>
            </div>
            <div>
              <h4 className="text-sm font-semibold text-gray-900 dark:text-white">
                {t('public.footer.company', 'Company')}
              </h4>
              <ul className="mt-3 space-y-2 text-sm text-gray-500 dark:text-gray-400">
                <li>
                  <Link href="/about" className="hover:text-gray-900 dark:hover:text-white">
                    {t('public.footer.links.about', 'About')}
                  </Link>
                </li>
                <li>
                  <Link href="/jobs" className="hover:text-gray-900 dark:hover:text-white">
                    {t('public.footer.links.careers', 'Open roles')}
                  </Link>
                </li>
                <li>
                  <Link href="/contact" className="hover:text-gray-900 dark:hover:text-white">
                    {t('public.footer.links.contact', 'Contact')}
                  </Link>
                </li>
              </ul>
            </div>
            <div>
              <h4 className="text-sm font-semibold text-gray-900 dark:text-white">
                {t('public.footer.legal', 'Legal')}
              </h4>
              <ul className="mt-3 space-y-2 text-sm text-gray-500 dark:text-gray-400">
                <li>
                  <Link href="/contact" className="hover:text-gray-900 dark:hover:text-white">
                    {t('public.footer.links.privacy', 'Privacy request')}
                  </Link>
                </li>
                <li>
                  <Link href="/about" className="hover:text-gray-900 dark:hover:text-white">
                    {t('public.footer.links.trust', 'Trust commitments')}
                  </Link>
                </li>
              </ul>
            </div>
          </div>
          <div className="mt-10 flex flex-col items-center justify-between gap-3 border-t border-gray-200 pt-6 dark:border-surface-800 sm:flex-row">
            <p className="text-xs text-gray-500 dark:text-gray-400">
              {t('public.footer.rights', '© 2026 AIROS, a Jabady product. All rights reserved.')}
            </p>
            <div className="flex items-center gap-3">
              <LanguageToggle />
              <ThemeToggle />
            </div>
          </div>
        </div>
      </footer>
    </div>
    </ToastProvider>
  );
}
