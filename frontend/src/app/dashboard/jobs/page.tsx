'use client';

import { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { Plus } from 'lucide-react';
import { errorText, Failure, FIELD, FOCUS, PageTitle, PRIMARY, Rows, SECONDARY } from '@/components/app/ui';
import { useDebounce } from '@/hooks';
import { useText } from '@/hooks/use-text';
import { JOB_STATUS, REMOTE } from '@/lib/jobs';
import { api } from '@/services/api/client';
import type { JobTypes } from '@/services/api/types';

const PAGE_SIZE = 25;

export default function JobsPage() {
  const text = useText();
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('');
  const [page, setPage] = useState(1);
  const [list, setList] = useState<JobTypes.JobListResponse | null>(null);
  const [failure, setFailure] = useState<string | null>(null);
  const query = useDebounce(search.trim(), 250);

  const load = useCallback(async () => {
    setFailure(null);
    try {
      setList(await api.jobs.list({ page: String(page), page_size: String(PAGE_SIZE), ...(query ? { search: query } : {}), ...(status ? { status } : {}) }));
    } catch (error) {
      setFailure(errorText(error));
    }
  }, [page, query, status]);

  useEffect(() => {
    void load();
  }, [load]);

  const filtered = query !== '' || status !== '';
  const pages = list ? Math.max(1, Math.ceil(list.total / PAGE_SIZE)) : 1;

  return (
    <>
      <PageTitle
        actions={
          <Link href="/dashboard/jobs/new" className={PRIMARY}>
            <Plus className="h-4 w-4" aria-hidden="true" />
            {text({ en: 'New job', fr: 'Nouveau poste' })}
          </Link>
        }
      >
        {text({ en: 'Jobs', fr: 'Postes' })}
      </PageTitle>

      <div className="mb-6 flex flex-wrap gap-4">
        <label className="min-w-0 flex-1 basis-64">
          <span className="font-semibold">{text({ en: 'Find a job', fr: 'Trouver un poste' })}</span>
          <input type="search" value={search} onChange={(event) => { setSearch(event.target.value); setPage(1); }} className={`${FIELD} mt-1 h-11`} />
        </label>
        <label className="w-full sm:w-48">
          <span className="font-semibold">{text({ en: 'Status', fr: 'Statut' })}</span>
          <select value={status} onChange={(event) => { setStatus(event.target.value); setPage(1); }} className={`${FIELD} mt-1 h-11 py-0`}>
            <option value="">{text({ en: 'Any', fr: 'Tous' })}</option>
            {Object.entries(JOB_STATUS).map(([id, label]) => (
              <option key={id} value={id}>
                {text(label)}
              </option>
            ))}
          </select>
        </label>
      </div>

      {failure ? (
        <Failure message={failure} onRetry={load} />
      ) : !list ? (
        <Rows />
      ) : list.data.length === 0 ? (
        <p className="border-t border-site-line py-8 text-lg text-site-muted">
          {filtered
            ? text({ en: 'No job matches. Try another word or status.', fr: 'Aucun poste ne correspond. Essayez un autre mot ou statut.' })
            : text({ en: 'No jobs yet. Create one and say what the person must be able to do.', fr: 'Aucun poste. Créez-en un et dites ce que la personne doit savoir faire.' })}
        </p>
      ) : (
        <ul className="border-t border-site-line">
          {list.data.map((job) => (
            <li key={job.id} className="relative grid gap-x-6 gap-y-1 border-b border-site-line py-4 hover:bg-site-panel sm:grid-cols-[minmax(0,1fr)_7rem_9rem_9rem] sm:items-center sm:px-2">
              <div className="min-w-0">
                <Link href={`/dashboard/jobs/${job.id}`} className={`break-words text-lg font-semibold after:absolute after:inset-0 ${FOCUS}`}>
                  {job.title}
                </Link>
                <p className="text-[0.95rem] text-site-muted">
                  {[job.department, job.location, job.remote_policy && REMOTE[job.remote_policy] ? text(REMOTE[job.remote_policy]) : null].filter(Boolean).join(', ')}
                </p>
              </div>
              <span>{JOB_STATUS[job.status] ? text(JOB_STATUS[job.status]) : job.status}</span>
              <span className={job.criteria_count ? 'text-site-muted' : 'font-semibold'}>
                {job.criteria_count
                  ? text({ en: `${job.criteria_count} criteria`, fr: `${job.criteria_count} critères` }).replace(/^1 criteria$/, '1 criterion').replace(/^1 critères$/, '1 critère')
                  : text({ en: 'No criteria yet', fr: 'Aucun critère' })}
              </span>
              <span className="text-site-muted">
                {text({ en: `${job.applicants_count} ${job.applicants_count === 1 ? 'applicant' : 'applicants'}`, fr: `${job.applicants_count} ${job.applicants_count > 1 ? 'candidatures' : 'candidature'}` })}
              </span>
            </li>
          ))}
        </ul>
      )}

      {pages > 1 && (
        <nav aria-label={text({ en: 'Pages', fr: 'Pages' })} className="mt-6 flex items-center gap-4">
          <button type="button" disabled={page === 1} onClick={() => setPage(page - 1)} className={SECONDARY}>
            {text({ en: 'Previous', fr: 'Précédent' })}
          </button>
          <span className="text-site-muted">{text({ en: `Page ${page} of ${pages}`, fr: `Page ${page} sur ${pages}` })}</span>
          <button type="button" disabled={page >= pages} onClick={() => setPage(page + 1)} className={SECONDARY}>
            {text({ en: 'Next', fr: 'Suivant' })}
          </button>
        </nav>
      )}
    </>
  );
}
