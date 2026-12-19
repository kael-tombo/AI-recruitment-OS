'use client';

import { useEffect, useState } from 'react';
import { ApplicationBoard } from '@/components/app/application-board';
import { FIELD, PageTitle } from '@/components/app/ui';
import { useText } from '@/hooks/use-text';
import { api } from '@/services/api/client';
import type { JobTypes } from '@/services/api/types';

export default function PipelinePage() {
  const text = useText();
  const [jobs, setJobs] = useState<JobTypes.JobSummary[]>([]);
  const [jobId, setJobId] = useState('');

  useEffect(() => {
    // The board works without the filter, so a failure here only hides it.
    api.jobs.list({ page_size: '100' }).then((list) => setJobs(list.data), () => setJobs([]));
  }, []);

  return (
    <>
      <PageTitle
        lead={text({
          en: 'An offer, a hire or a rejection opens the review, where a person gives the reason.',
          fr: 'Une offre, une embauche ou un refus ouvre la revue, où une personne donne la raison.',
        })}
        actions={
          jobs.length > 0 && (
            <label className="w-full sm:w-72">
              <span className="font-semibold">{text({ en: 'Job', fr: 'Poste' })}</span>
              <select value={jobId} onChange={(event) => setJobId(event.target.value)} className={`${FIELD} mt-1 h-11 py-0`}>
                <option value="">{text({ en: 'All jobs', fr: 'Tous les postes' })}</option>
                {jobs.map((job) => (
                  <option key={job.id} value={job.id}>
                    {job.title}
                  </option>
                ))}
              </select>
            </label>
          )
        }
      >
        {text({ en: 'Pipeline', fr: 'Processus' })}
      </PageTitle>
      <ApplicationBoard key={jobId} jobId={jobId || undefined} />
    </>
  );
}
