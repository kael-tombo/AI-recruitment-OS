'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useEffect, useRef, useState } from 'react';
import { ChevronDown, Menu, X } from 'lucide-react';
import { BrandMark } from '@/components/brand-mark';
import { ThemeToggle } from '@/components/ui/theme-toggle';
import { SOLUTIONS } from '@/content/solutions';
import { useText } from '@/hooks/use-text';
import { GROUPS } from '@/lib/registry';
import { LanguageSwitch } from './language-switch';
import { ProductIcon } from './product-icon';
import { Status } from './status';
import { Container } from './ui';

type Panel = 'products' | 'solutions' | 'mobile';

const FOCUS = 'focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-site-accent';
const LINK = `min-h-11 items-center gap-1 rounded px-3 text-[0.95rem] font-medium text-site-text hover:text-site-accent ${FOCUS}`;

const PAGES = [
  { href: '/trust-center', name: { en: 'Trust', fr: 'Confiance' } },
  { href: '/pricing', name: { en: 'Pricing', fr: 'Tarifs' } },
  { href: '/about', name: { en: 'About', fr: 'À propos' } },
];

export function SiteHeader() {
  const text = useText();
  const pathname = usePathname();
  const [panel, setPanel] = useState<Panel | null>(null);
  const header = useRef<HTMLElement>(null);
  const opener = useRef<HTMLButtonElement | null>(null);

  useEffect(() => setPanel(null), [pathname]);

  useEffect(() => {
    if (!panel) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key !== 'Escape') return;
      setPanel(null);
      opener.current?.focus();
    };
    const onPointer = (event: PointerEvent) => {
      if (!header.current?.contains(event.target as Node)) setPanel(null);
    };
    document.addEventListener('keydown', onKey);
    document.addEventListener('pointerdown', onPointer);
    return () => {
      document.removeEventListener('keydown', onKey);
      document.removeEventListener('pointerdown', onPointer);
    };
  }, [panel]);

  const toggle = (name: Panel) => (event: React.MouseEvent<HTMLButtonElement>) => {
    opener.current = event.currentTarget;
    setPanel((open) => (open === name ? null : name));
  };
  const close = () => setPanel(null);

  const products = (
    <div className="gap-x-10 sm:columns-2 lg:columns-3">
      {GROUPS.map((group) => (
        <div key={group.id} className="mb-8 break-inside-avoid">
          <p className="border-b border-site-line pb-2 text-sm font-semibold text-site-muted">{text(group.name)}</p>
          <ul className="mt-2">
            {group.products.map((product) => (
              <li key={product.id}>
                <Link href={`/products/${product.id}`} onClick={close} className={`flex gap-3 rounded py-2.5 hover:text-site-accent ${FOCUS}`}>
                  <ProductIcon id={product.id} className="mt-0.5 h-5 w-5 shrink-0 text-site-accent" />
                  <span className="min-w-0">
                    <span className="flex flex-wrap items-baseline gap-x-3 font-semibold">
                      {product.name}
                      <Status value={product.status} className="font-normal" />
                    </span>
                    <span className="mt-0.5 block text-sm leading-snug text-site-muted">{text(product.summary)}</span>
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </div>
      ))}
    </div>
  );

  const solutions = (
    <ul className="grid gap-x-10 lg:grid-cols-4">
      {SOLUTIONS.map((solution) => (
        <li key={solution.slug}>
          <Link href={`/solutions/${solution.slug}`} onClick={close} className={`block rounded py-2.5 hover:text-site-accent ${FOCUS}`}>
            <span className="font-semibold">{text(solution.name)}</span>
            <span className="mt-0.5 block text-sm text-site-muted">{text(solution.title)}</span>
          </Link>
        </li>
      ))}
    </ul>
  );

  const disclosure = (name: 'products' | 'solutions', label: string) => (
    <button type="button" className={`inline-flex ${LINK}`} aria-expanded={panel === name} aria-controls={`site-${name}`} onClick={toggle(name)}>
      {label}
      <ChevronDown className={`h-4 w-4 transition-transform ${panel === name ? 'rotate-180' : ''}`} aria-hidden="true" />
    </button>
  );
  const sheet = 'absolute inset-x-0 top-full max-h-[calc(100dvh-4rem)] overflow-y-auto border-b border-site-line bg-site-page shadow-xl';

  return (
    <header ref={header} className={`sticky top-0 z-40 border-b border-site-line bg-site-page text-site-text ${pathname === '/' ? 'dark' : ''}`}>
      <Container className={`flex h-16 items-center justify-between gap-4 ${pathname === '/' ? '!max-w-[84rem]' : ''}`}>
        <Link href="/" className={`flex items-center gap-2.5 rounded ${FOCUS}`}>
          <BrandMark />
          <span className="font-display text-xl font-bold tracking-tight">AIROS</span>
        </Link>

        <nav aria-label={text({ en: 'Main', fr: 'Principale' })} className="hidden items-center lg:flex">
          {disclosure('products', text({ en: 'Products', fr: 'Produits' }))}
          {disclosure('solutions', 'Solutions')}
          {PAGES.map((page) => (
            <Link key={page.href} href={page.href} className={`inline-flex ${LINK}`} aria-current={pathname === page.href ? 'page' : undefined}>
              {text(page.name)}
            </Link>
          ))}
        </nav>

        <div className="flex items-center gap-2">
          <div className="hidden sm:block">
            <LanguageSwitch />
          </div>
          <Link href="/login" className={`hidden lg:inline-flex ${LINK}`}>
            {text({ en: 'Sign in', fr: 'Connexion' })}
          </Link>
          <Link
            href="/register"
            className={`inline-flex min-h-11 items-center whitespace-nowrap rounded-md bg-airos-navy px-4 text-[0.95rem] font-semibold text-white hover:bg-airos-teal dark:bg-site-accent dark:text-site-onaccent dark:hover:bg-white ${FOCUS}`}
          >
            {text({ en: 'Create account', fr: 'Créer un compte' })}
          </Link>
          <button
            type="button"
            className={`inline-flex h-11 w-11 items-center justify-center rounded lg:hidden ${FOCUS}`}
            aria-expanded={panel === 'mobile'}
            aria-controls="site-mobile"
            aria-label="Menu"
            onClick={toggle('mobile')}
          >
            {panel === 'mobile' ? <X className="h-6 w-6" aria-hidden="true" /> : <Menu className="h-6 w-6" aria-hidden="true" />}
          </button>
        </div>
      </Container>

      <div id="site-products" hidden={panel !== 'products'} className={`${sheet} pt-8`}>
        {panel === 'products' && <Container>{products}</Container>}
      </div>
      <div id="site-solutions" hidden={panel !== 'solutions'} className={`${sheet} py-6`}>
        {panel === 'solutions' && <Container>{solutions}</Container>}
      </div>
      <div id="site-mobile" hidden={panel !== 'mobile'} className={`${sheet} py-6 lg:hidden`}>
        {panel === 'mobile' && (
          <Container className="space-y-8">
            <ul className="grid grid-cols-2 gap-x-4">
              {[...PAGES, { href: '/login', name: { en: 'Sign in', fr: 'Connexion' } }].map((page) => (
                <li key={page.href}>
                  <Link href={page.href} onClick={close} className={`flex min-h-11 items-center font-semibold ${FOCUS}`}>
                    {text(page.name)}
                  </Link>
                </li>
              ))}
            </ul>
            {solutions}
            {products}
            <div className="flex items-center justify-between border-t border-site-line pt-4">
              <LanguageSwitch />
              <ThemeToggle />
            </div>
          </Container>
        )}
      </div>
    </header>
  );
}
