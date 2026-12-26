'use client';

import { use, useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { errorText, Failure, LINK, PageTitle, Rows } from '@/components/app/ui';
import { useText } from '@/hooks/use-text';
import { ALL_STAGES, STAGE } from '@/lib/applications';
import { api } from '@/services/api/client';
import type { ApplicationTypes, GuideTypes } from '@/services/api/types';
import { Criterion } from './criterion';
import { DecisionForm, DecisionRecord } from './decision';

export default function ReviewPage(props: { params: Promise<{ id: string }>; searchParams: Promise<{ to?: string }> }) {
  const params = use(props.params);
  const searchParams = use(props.searchParams);
  const text = useText();
  const [review, setReview] = useState<ApplicationTypes.Detail | null>(null);
  const [questions, setQuestions] = useState<GuideTypes.Question[]>([]);
  const [failure, setFailure] = useState<string | null>(null);

  const load = useCallback(async () => {
    setFailure(null);
    try {
      setReview(await api.applications.get(params.id));
    } catch (error) {
      setFailure(errorText(error));
    }
  }, [params.id]);

  useEffect(() => {
    void load();
  }, [load]);

  const jobId = review?.job_id;
  useEffect(() => {
    // The review works without a guide, so a failure here only hides the questions.
    if (jobId) api.guides.ofJob(jobId).then((guides) => setQuestions(guides.approved?.questions ?? []), () => undefined);
  }, [jobId]);

  if (failure) return <Failure message={failure} onRetry={load} />;
  if (!review) return <Rows />;

  const gaps = review.criteria.filter((criterion) => !review.evidence.some((item) => item.criterion === criterion));
  const asked = ALL_STAGES.find((stage) => stage === searchParams.to);

  return (
    <>
      <PageTitle
        back={{ href: '/dashboard/pipeline', label: text({ en: 'Pipeline', fr: 'Processus' }) }}
        lead={
          <>
            <Link href={`/dashboard/jobs/${review.job_id}`} className={LINK}>
              {review.job_title}
            </Link>
            {`, ${text(STAGE[review.stage]).toLowerCase()}`}
          </>
        }
        actions={
          <Link href={`/dashboard/candidates/${review.candidate_id}`} className={LINK}>
            {text({ en: 'Full profile', fr: 'Profil complet' })}
          </Link>
        }
      >
        {review.candidate_name}
      </PageTitle>

      <div className="grid gap-x-14 gap-y-12 xl:grid-cols-[minmax(0,1fr)_23rem]">
        <section aria-labelledby="evidence-title">
          <h2 id="evidence-title" className="text-xl font-semibold">
            {text({ en: 'What the job needs, and what was shown', fr: 'Ce que demande le poste, et ce qui a été montré' })}
          </h2>
          {review.criteria.length === 0 ? (
            <p className="mt-6 border-t border-site-line pt-6 text-site-muted">
              {text({ en: 'This job has no criteria, so there is nothing to compare people against. ', fr: 'Ce poste n’a pas de critères : il n’y a rien à quoi comparer les personnes. ' })}
              <Link href={`/dashboard/jobs/${review.job_id}`} className={LINK}>
                {text({ en: 'Add criteria to the job', fr: 'Ajouter des critères au poste' })}
              </Link>
            </p>
          ) : (
            <ol className="mt-6">
              {review.criteria.map((criterion) => (
                <Criterion key={criterion} reviewId={review.id} name={criterion} questions={questions.filter((item) => item.criterion === criterion)} evidence={review.evidence.filter((item) => item.criterion === criterion)} onChange={load} />
              ))}
            </ol>
          )}
        </section>
        <div className="xl:sticky xl:top-24 xl:self-start">
          <DecisionForm key={review.stage} review={review} gaps={gaps} initial={asked} onDecided={load} />
        </div>
      </div>

      {review.decisions.length > 0 && (
        <section aria-labelledby="record-title" className="mt-16">
          <h2 id="record-title" className="text-xl font-semibold">
            {text({ en: 'Decisions on record', fr: 'Décisions enregistrées' })}
          </h2>
          <ol className="mt-6 border-t border-site-line">
            {review.decisions.map((decision) => (
              <DecisionRecord key={decision.id} decision={decision} canDecide={review.can_decide} onChange={load} />
            ))}
          </ol>
        </section>
      )}
    </>
  );
}
