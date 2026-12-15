import Link from 'next/link';
import type { ReactNode } from 'react';
import { ArrowRight } from 'lucide-react';

const FOCUS = 'focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-site-accent';

export function Container({ children, className = '' }: { children: ReactNode; className?: string }) {
  return <div className={`mx-auto w-full max-w-6xl px-5 sm:px-8 ${className}`}>{children}</div>;
}

export function Section({ id, title, intro, children, tone = 'page' }: { id?: string; title: string; intro?: string; children: ReactNode; tone?: 'page' | 'panel' }) {
  return (
    <section id={id} className={`scroll-mt-20 border-t border-site-line py-20 sm:py-28 ${tone === 'panel' ? 'bg-site-panel' : ''}`}>
      <Container>
        <h2 className="max-w-3xl font-display text-3xl font-semibold leading-tight tracking-tight text-site-text sm:text-4xl">{title}</h2>
        {intro && <p className="mt-5 max-w-2xl text-lg leading-relaxed text-site-muted">{intro}</p>}
        <div className="mt-12">{children}</div>
      </Container>
    </section>
  );
}

export function PrimaryLink({ href, children }: { href: string; children: ReactNode }) {
  return (
    <Link href={href} className={`inline-flex min-h-12 items-center justify-center gap-2 rounded-md bg-airos-navy px-5 py-3 font-semibold text-white transition-colors hover:bg-airos-teal dark:bg-site-accent dark:text-site-onaccent dark:hover:bg-white ${FOCUS}`}>
      {children}
    </Link>
  );
}

export function TextLink({ href, children }: { href: string; children: ReactNode }) {
  return (
    <Link href={href} className={`group inline-flex min-h-11 items-center gap-2 font-semibold text-site-accent underline-offset-4 hover:underline ${FOCUS}`}>
      {children}
      <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5 rtl:rotate-180" aria-hidden="true" />
    </Link>
  );
}

export function PageIntro({ title, lead, children }: { title: string; lead: string; children?: ReactNode }) {
  return (
    <Container className="pb-16 pt-16 sm:pb-20 sm:pt-24">
      <h1 className="max-w-4xl font-display text-4xl font-semibold leading-[1.05] tracking-tight text-site-text sm:text-6xl">{title}</h1>
      <p className="mt-6 max-w-2xl text-lg leading-relaxed text-site-muted sm:text-xl">{lead}</p>
      {children && <div className="mt-8">{children}</div>}
    </Container>
  );
}
