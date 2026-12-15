'use client';

import Link from 'next/link';
import { BrandMark } from '@/components/brand-mark';
import { ThemeToggle } from '@/components/ui/theme-toggle';
import { SOLUTIONS } from '@/content/solutions';
import { useText } from '@/hooks/use-text';
import { PRODUCTS, type Text } from '@/lib/registry';
import { LanguageSwitch } from './language-switch';
import { Container } from './ui';

export function SiteFooter() {
  const text = useText();
  const columns: { title: Text; wide?: boolean; links: { href: string; label: string }[] }[] = [
    { title: { en: 'Products', fr: 'Produits' }, wide: true, links: PRODUCTS.map((p) => ({ href: `/products/${p.id}`, label: p.name })) },
    { title: { en: 'Solutions', fr: 'Solutions' }, links: SOLUTIONS.map((s) => ({ href: `/solutions/${s.slug}`, label: text(s.name) })) },
    {
      title: { en: 'Company', fr: 'Entreprise' },
      links: [
        { href: '/about', label: text({ en: 'About', fr: 'À propos' }) },
        { href: '/trust-center', label: text({ en: 'Trust', fr: 'Confiance' }) },
        { href: '/pricing', label: text({ en: 'Pricing', fr: 'Tarifs' }) },
        { href: '/contact', label: 'Contact' },
        { href: '/contact?intent=privacy', label: text({ en: 'Privacy request', fr: 'Demande vie privée' }) },
      ],
    },
  ];

  return (
    <footer className="border-t border-site-line bg-site-panel">
      <Container className="py-14">
        <div className="grid gap-10 md:grid-cols-5">
          <div className="flex items-start gap-2.5">
            <BrandMark />
            <span className="font-display text-xl font-bold leading-9 tracking-tight">AIROS</span>
          </div>
          {columns.map((column) => (
            <nav key={column.title.en} aria-label={text(column.title)} className={column.wide ? 'md:col-span-2' : ''}>
              <p className="text-sm font-semibold">{text(column.title)}</p>
              <ul className={`mt-3 ${column.wide ? 'grid grid-cols-2 gap-x-6' : ''}`}>
                {column.links.map((link) => (
                  <li key={link.href}>
                    <Link href={link.href} className="inline-flex min-h-9 items-center text-sm text-site-muted underline-offset-4 hover:text-site-text hover:underline">
                      {link.label}
                    </Link>
                  </li>
                ))}
              </ul>
            </nav>
          ))}
        </div>
        <div className="mt-12 flex flex-wrap items-center justify-between gap-4 border-t border-site-line pt-6">
          <p className="text-sm text-site-muted">{text({ en: '© 2026 Jabady. AIROS is a Jabady product.', fr: '© 2026 Jabady. AIROS est un produit Jabady.' })}</p>
          <div className="flex items-center gap-4">
            <LanguageSwitch />
            <ThemeToggle />
          </div>
        </div>
      </Container>
    </footer>
  );
}
