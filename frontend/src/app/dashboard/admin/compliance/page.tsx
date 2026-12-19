'use client';

import Link from 'next/link';
import { LINK, PageTitle } from '@/components/app/ui';
import { TrustTable } from '@/components/site/trust-view';
import { useText } from '@/hooks/use-text';

/** The same list the public sees. AIROS runs no automatic audit, so it shows no score. */
export default function CompliancePage() {
  const text = useText();
  return (
    <>
      <PageTitle
        back={{ href: '/dashboard/admin', label: text({ en: 'Administration', fr: 'Administration' }) }}
        lead={text({
          en: 'AIROS holds no certification and has had no outside audit. This is what it does today, and what is missing.',
          fr: 'AIROS n’a aucune certification et n’a pas été audité par un tiers. Voici ce qu’il fait aujourd’hui, et ce qui manque.',
        })}
        actions={
          <Link href="/contact?intent=privacy" className={LINK}>
            {text({ en: 'Make a privacy request', fr: 'Faire une demande vie privée' })}
          </Link>
        }
      >
        {text({ en: 'Data and compliance', fr: 'Données et conformité' })}
      </PageTitle>
      <TrustTable />
    </>
  );
}
