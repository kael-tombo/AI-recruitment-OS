'use client';

import Link from 'next/link';
import { PageTitle, PRIMARY } from '@/components/app/ui';
import { useText } from '@/hooks/use-text';

export default function DashboardNotFound() {
  const text = useText();
  return (
    <PageTitle
      lead={text({ en: 'It may have been deleted, or the address is wrong.', fr: 'Elle a peut-être été supprimée, ou l’adresse est fausse.' })}
      actions={
        <Link href="/dashboard" className={PRIMARY}>
          {text({ en: 'Go to your home page', fr: 'Aller à votre accueil' })}
        </Link>
      }
    >
      {text({ en: 'Page not found', fr: 'Page introuvable' })}
    </PageTitle>
  );
}
