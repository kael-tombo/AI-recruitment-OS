'use client';

import { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useToast } from '@/components/ui/toast';
import { useText } from '@/hooks/use-text';
import { ALL_STAGES, CLOSED_STAGES, daysSince, needsDecision, OPEN_STAGES, STAGE, waiting } from '@/lib/applications';
import { api } from '@/services/api/client';
import type { ApplicationTypes } from '@/services/api/types';
import { Coverage, errorText, Failure, FIELD, FOCUS, Rows } from './ui';

type Stage = ApplicationTypes.Stage;

/** Applications by stage, for one job or for all of them. */
export function ApplicationBoard({ jobId, refresh = 0 }: { jobId?: string; refresh?: number }) {
  const text = useText();
  const router = useRouter();
  const { push } = useToast();
  const [list, setList] = useState<ApplicationTypes.List | null>(null);
  const [failure, setFailure] = useState<string | null>(null);
  const [moving, setMoving] = useState<string | null>(null);

  const load = useCallback(async () => {
    setFailure(null);
    try {
      setList(await api.applications.list({ limit: '500', ...(jobId ? { job_id: jobId } : {}) }));
    } catch (error) {
      setFailure(errorText(error));
    }
  }, [jobId]);

  useEffect(() => {
    void load();
  }, [load, refresh]);

  const move = async (item: ApplicationTypes.Summary, to: Stage) => {
    if (needsDecision(item.stage, to)) {
      router.push(`/dashboard/reviews/${item.id}?to=${to}#decision`);
      return;
    }
    setMoving(item.id);
    try {
      await api.applications.move(item.candidate_id, item.id, to);
      await load();
    } catch (error) {
      push('error', errorText(error));
    } finally {
      setMoving(null);
    }
  };

  if (failure) return <Failure message={failure} onRetry={load} />;
  if (!list) return <Rows />;

  const entry = (item: ApplicationTypes.Summary) => (
    <li key={item.id} className="border-t border-site-line py-4">
      <Link href={`/dashboard/reviews/${item.id}`} className={`block break-words text-lg font-semibold leading-snug hover:text-site-accent hover:underline hover:underline-offset-4 ${FOCUS}`}>
        {item.candidate_name}
      </Link>
      {!jobId && <p className="text-[0.95rem] text-site-muted">{item.job_title}</p>}
      <Coverage shown={item.criteria_with_evidence} total={item.criteria_total} className="mt-2" />
      <div className="mt-3 flex items-center gap-3">
        <label className="min-w-0 flex-1">
          <span className="sr-only">{text({ en: `Stage for ${item.candidate_name}`, fr: `Étape de ${item.candidate_name}` })}</span>
          <select value={item.stage} disabled={moving === item.id} onChange={(event) => void move(item, event.target.value as Stage)} className={`${FIELD} h-11 py-0`}>
            {ALL_STAGES.map((stage) => (
              <option key={stage} value={stage}>
                {text(STAGE[stage])}
                {needsDecision(item.stage, stage) ? text({ en: ' (decision)', fr: ' (décision)' }) : ''}
              </option>
            ))}
          </select>
        </label>
        <span className="shrink-0 text-[0.95rem] text-site-muted" title={text({ en: 'Time in this stage', fr: 'Temps à cette étape' })}>
          {text(waiting(daysSince(item.last_stage_change)))}
        </span>
      </div>
    </li>
  );

  const column = (stage: Stage) => {
    const items = list.data.filter((item) => item.stage === stage);
    return (
      <section key={stage} aria-labelledby={`stage-${stage}`} className="min-w-0">
        <h2 id={`stage-${stage}`} className="flex items-baseline justify-between pb-3 text-lg font-semibold">
          {text(STAGE[stage])}
          <span className="tabular-nums text-site-muted">{list.by_stage[stage]}</span>
        </h2>
        {items.length > 0 ? (
          <ul>{items.map(entry)}</ul>
        ) : (
          <p className="border-t border-site-line py-4 text-[0.95rem] text-site-muted">{text({ en: 'Nobody here', fr: 'Personne ici' })}</p>
        )}
      </section>
    );
  };

  return (
    <div className="space-y-12">
      {list.data.length < list.total && (
        <p className="text-site-muted">
          {text({
            en: `Showing the ${list.data.length} that have waited longest, of ${list.total}. Choose a job to see fewer.`,
            fr: `Les ${list.data.length} plus anciennes sur ${list.total}. Choisissez un poste pour en voir moins.`,
          })}
        </p>
      )}
      <div className="grid gap-x-8 gap-y-10 sm:grid-cols-2 xl:grid-cols-4">{OPEN_STAGES.map(column)}</div>
      <div className="grid gap-x-8 gap-y-10 border-t-2 border-site-text pt-6 sm:grid-cols-2">{CLOSED_STAGES.map(column)}</div>
    </div>
  );
}
