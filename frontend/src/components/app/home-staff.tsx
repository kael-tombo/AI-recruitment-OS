'use client';

import { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { useText } from '@/hooks/use-text';
import { ALL_STAGES, daysSince, OPEN_STAGES, STAGE, waiting } from '@/lib/applications';
import { api } from '@/services/api/client';
import type { ApplicationTypes, JobTypes, LetterTypes } from '@/services/api/types';
import { Coverage, errorText, Failure, FOCUS, LINK, PageTitle, PRIMARY, Rows } from './ui';

const QUEUE = 8;

/** Who has waited longest for a person to look at their application. */
export function StaffHome() {
  const text = useText();
  const [list, setList] = useState<ApplicationTypes.List | null>(null);
  const [jobs, setJobs] = useState<JobTypes.JobSummary[] | null>(null);
  const [answers, setAnswers] = useState<LetterTypes.Waiting[]>([]);
  const [failure, setFailure] = useState<string | null>(null);

  const load = useCallback(async () => {
    setFailure(null);
    try {
      const [applications, allJobs, unanswered] = await Promise.all([
        api.applications.list({ limit: '500' }),
        api.jobs.list({ page_size: '100' }),
        api.letters.waiting(),
      ]);
      setAnswers(unanswered);
      setList(applications);
      setJobs(allJobs.data);
    } catch (error) {
      setFailure(errorText(error));
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  if (failure) return <Failure message={failure} onRetry={load} />;
  if (!list || !jobs) return <Rows />;

  const queue = list.data.filter((item) => OPEN_STAGES.includes(item.stage));
  const open = OPEN_STAGES.reduce((sum, stage) => sum + list.by_stage[stage], 0);
  const unclear = jobs.filter((job) => job.criteria_count === 0 && job.status !== 'closed');

  if (jobs.length === 0) {
    return (
      <PageTitle
        lead={text({
          en: 'Start with one job. Say what the person must be able to do, then collect evidence for each point.',
          fr: 'Commencez par un poste. Dites ce que la personne doit savoir faire, puis réunissez une preuve pour chaque point.',
        })}
        actions={
          <Link href="/dashboard/jobs/new" className={PRIMARY}>
            {text({ en: 'Create a job', fr: 'Créer un poste' })}
          </Link>
        }
      >
        {text({ en: 'No jobs yet', fr: 'Aucun poste' })}
      </PageTitle>
    );
  }

  return (
    <>
      <PageTitle lead={open > 0 ? text({ en: 'Longest wait first.', fr: 'L’attente la plus longue d’abord.' }) : undefined}>
        {open === 0
          ? answers.length > 0
            ? text({ en: 'No open applications', fr: 'Aucune candidature en cours' })
            : text({ en: 'Nobody is waiting', fr: 'Personne n’attend' })
          : text({
              en: `${open} ${open === 1 ? 'person is' : 'people are'} waiting for an answer`,
              fr: `${open} ${open === 1 ? 'personne attend' : 'personnes attendent'} une réponse`,
            })}
      </PageTitle>

      {answers.length > 0 && (
        <section aria-labelledby="answers-title" className="mb-12">
          <h2 id="answers-title" className="text-xl font-semibold">
            {text({ en: 'Candidates who answered a decision', fr: 'Personnes qui ont répondu à une décision' })}
          </h2>
          <p className="mt-1 text-site-muted">{text({ en: 'Nobody has replied to them yet.', fr: 'Personne ne leur a encore répondu.' })}</p>
          <ul className="mt-3 border-t border-site-line">
            {answers.map((item) => (
              <li key={`${item.application_id}${item.answered_at}`} className="border-b border-site-line py-3">
                <Link href={`/dashboard/reviews/${item.application_id}`} className={`break-words text-lg ${LINK}`}>
                  {item.candidate_name}
                </Link>
                <span className="block text-[0.95rem] text-site-muted">
                  {item.job_title}, {text(waiting(daysSince(item.answered_at))).toLowerCase()}
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}

      <div className="grid gap-x-14 gap-y-12 xl:grid-cols-[minmax(0,1fr)_20rem]">
        <section aria-label={text({ en: 'Waiting', fr: 'En attente' })}>
          <ul className="border-t border-site-line">
            {queue.slice(0, QUEUE).map((item) => (
              <li key={item.id} className="relative grid gap-x-6 gap-y-1 border-b border-site-line py-4 hover:bg-site-panel sm:grid-cols-[6rem_minmax(0,1fr)_auto] sm:items-center sm:px-2">
                <span className="text-lg font-semibold tabular-nums">{text(waiting(daysSince(item.last_stage_change)))}</span>
                <span className="min-w-0">
                  <Link href={`/dashboard/reviews/${item.id}`} className={`break-words text-lg font-semibold after:absolute after:inset-0 ${FOCUS}`}>
                    {item.candidate_name}
                  </Link>
                  <span className="block text-[0.95rem] text-site-muted">
                    {item.job_title}, {text(STAGE[item.stage]).toLowerCase()}
                  </span>
                </span>
                <Coverage shown={item.criteria_with_evidence} total={item.criteria_total} />
              </li>
            ))}
          </ul>
          {open > QUEUE && (
            <Link href="/dashboard/pipeline" className={`mt-5 inline-flex min-h-9 items-center ${LINK}`}>
              {text({ en: `See all ${open} in the pipeline`, fr: `Voir les ${open} dans le processus` })}
            </Link>
          )}
        </section>

        <div className="space-y-10">
          <section aria-labelledby="stages-title">
            <h2 id="stages-title" className="text-xl font-semibold">
              {text({ en: 'By stage', fr: 'Par étape' })}
            </h2>
            <dl className="mt-3 border-t border-site-line">
              {ALL_STAGES.map((stage) => (
                <div key={stage} className="flex justify-between border-b border-site-line py-2.5">
                  <dt>{text(STAGE[stage])}</dt>
                  <dd className="font-semibold tabular-nums">{list.by_stage[stage]}</dd>
                </div>
              ))}
            </dl>
          </section>
          {unclear.length > 0 && (
            <section aria-labelledby="unclear-title">
              <h2 id="unclear-title" className="text-xl font-semibold">
                {text({ en: 'Jobs with no criteria', fr: 'Postes sans critères' })}
              </h2>
              <p className="mt-1 text-site-muted">{text({ en: 'Reviewers have nothing to look for.', fr: 'Il n’y a rien à chercher pendant la revue.' })}</p>
              <ul className="mt-3 border-t border-site-line">
                {unclear.slice(0, 5).map((job) => (
                  <li key={job.id} className="border-b border-site-line">
                    <Link href={`/dashboard/jobs/${job.id}`} className={`flex min-h-11 items-center ${LINK}`}>
                      {job.title}
                    </Link>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </div>
      </div>
    </>
  );
}
