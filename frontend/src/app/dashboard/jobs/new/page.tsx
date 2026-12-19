'use client';

import { useRouter } from 'next/navigation';
import { JobForm } from '@/components/app/job-form';
import { PageTitle } from '@/components/app/ui';
import { useText } from '@/hooks/use-text';
import { api } from '@/services/api/client';

export default function NewJobPage() {
  const text = useText();
  const router = useRouter();
  return (
    <>
      <PageTitle
        back={{ href: '/dashboard/jobs', label: text({ en: 'Jobs', fr: 'Postes' }) }}
        lead={text({ en: 'It stays a draft until you open it.', fr: 'Il reste en brouillon jusqu’à son ouverture.' })}
      >
        {text({ en: 'New job', fr: 'Nouveau poste' })}
      </PageTitle>
      <JobForm
        submitLabel={text({ en: 'Create draft', fr: 'Créer le brouillon' })}
        onCancel={() => router.push('/dashboard/jobs')}
        onSubmit={async (values) => {
          const job = await api.jobs.create(values);
          router.push(`/dashboard/jobs/${job.id}`);
        }}
      />
    </>
  );
}
