'use client';

import Link from 'next/link';
import { ConnectionStatus, ErrorBoundary, GlobalSearch, LanguageToggle, MobileNav, NotificationProvider, NotificationsBell, ThemeToggle, UserMenu } from '@/components';
import { SkipLinks } from '@/components/accessibility/skip-links';
import { AppNav } from '@/components/app/nav';
import { OpenScreens } from '@/components/app/open-screens';
import { BrandMark } from '@/components/brand-mark';
import { ToastProvider } from '@/components/ui/toast';
import { useText } from '@/hooks/use-text';

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const text = useText();
  return (
    <ToastProvider>
      <NotificationProvider position="top-right" maxNotifications={5}>
        <SkipLinks />
        <div className="min-h-screen bg-site-page text-site-text lg:grid lg:grid-cols-[15rem_minmax(0,1fr)]">
          <aside className="sticky top-0 hidden h-dvh flex-col border-e border-site-line bg-site-panel lg:flex">
            <Link
              href="/dashboard"
              className="mx-3 flex h-16 shrink-0 items-center gap-2.5 rounded px-1 focus-visible:outline focus-visible:outline-2 focus-visible:outline-site-accent"
            >
              <BrandMark />
              <span className="text-xl font-bold tracking-tight">AIROS</span>
            </Link>
            <nav id="primary-nav" tabIndex={-1} aria-label={text({ en: 'Main', fr: 'Principale' })} className="scrollbar-thin flex-1 overflow-y-auto px-3 py-4 outline-none">
              <AppNav />
            </nav>
          </aside>

          <div className="min-w-0">
            <header className="sticky top-0 z-30 flex h-16 items-center gap-2 border-b border-site-line bg-site-page px-3 sm:gap-3 sm:px-6 lg:px-8">
              <MobileNav />
              <div className="min-w-0 flex-1">
                <GlobalSearch />
              </div>
              <div className="flex items-center gap-1 sm:gap-2">
                <div className="hidden sm:block">
                  <ConnectionStatus />
                </div>
                <div className="hidden sm:block">
                  <ThemeToggle />
                </div>
                <LanguageToggle />
                <NotificationsBell />
                <UserMenu />
              </div>
            </header>
            <main id="main-content" tabIndex={-1} className="mx-auto max-w-[88rem] px-4 py-6 outline-none sm:px-6 lg:px-8 lg:py-8">
              <ErrorBoundary level="page" showHomeButton>
                <OpenScreens>{children}</OpenScreens>
              </ErrorBoundary>
            </main>
          </div>
        </div>
      </NotificationProvider>
    </ToastProvider>
  );
}
