import { SiteFooter } from '@/components/site/footer';
import { SiteHeader } from '@/components/site/header';
import { SkipLink } from '@/components/site/skip-link';
import { ToastProvider } from '@/components/ui/toast';
import { displayFont } from '@/lib/fonts';

export default function PublicLayout({ children }: { children: React.ReactNode }) {
  return (
    <ToastProvider>
      <div className={`${displayFont.variable} flex min-h-screen flex-col bg-site-page text-site-text`}>
        <SkipLink />
        <SiteHeader />
        <main id="content" tabIndex={-1} className="flex-1 outline-none">
          {children}
        </main>
        <SiteFooter />
      </div>
    </ToastProvider>
  );
}
