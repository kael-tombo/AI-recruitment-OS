'use client';

import { use, useCallback, useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { AddApplicant } from '@/components/app/add-applicant';
import { ApplicationBoard } from '@/components/app/application-board';
import { InterviewGuide } from '@/components/app/interview-guide';
import { JobForm } from '@/components/app/job-form';
import { errorText, Failure, FIELD, PageTitle, Rows, SECONDARY } from '@/components/app/ui';
import { ConfirmDialog } from '@/components/ui/confirm-dialog';
import { useToast } from '@/components/ui/toast';
import { useText } from '@/hooks/use-text';
import { JOB_STATUS, JOB_TYPE, REMOTE } from '@/lib/jobs';
import { api } from '@/services/api/client';
import type { JobTypes } from '@/services/api/types';

export default function JobPage(props: { params: Promise<{ id: string }> }) {
  const params = use(props.params);
  const text = useText();
  const router = useRouter();
  const { push } = useToast();
  const [job, setJob] = useState<JobTypes.JobDetail | null>(null);
  const [failure, setFailure] = useState<string | null>(null);
  const [editing, setEditing] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [changes, setChanges] = useState(0);

  const load = useCallback(async () => {
    setFailure(null);
    try {
      setJob(await api.jobs.get(params.id));
    } catch (error) {
      setFailure(errorText(error));
    }
  }, [params.id]);

  useEffect(() => {
    void load();
  }, [load]);

  if (failure) return <Failure message={failure} onRetry={load} />;
  if (!job) return <Rows />;

  const back = { href: '/dashboard/jobs', label: text({ en: 'Jobs', fr: 'Postes' }) };

  if (editing) {
    return (
      <>
        <PageTitle back={back}>{text({ en: `Edit ${job.title}`, fr: `Modifier ${job.title}` })}</PageTitle>
        <JobForm
          job={job}
          submitLabel={text({ en: 'Save changes', fr: 'Enregistrer' })}
          onCancel={() => setEditing(false)}
          onSubmit={async (values) => {
            await api.jobs.update(job.id, values);
            await load();
            setEditing(false);
          }}
        />
      </>
    );
  }

  const setStatus = async (status: string) => {
    try {
      await api.jobs.update(job.id, { status });
      await load();
    } catch (error) {
      push('error', errorText(error));
    }
  };

  const remove = async () => {
    try {
      await api.jobs.delete(job.id);
      router.push('/dashboard/jobs');
    } catch (error) {
      setDeleting(false);
      push('error', errorText(error));
    }
  };

  const facts = [job.department, job.location, job.remote_policy && REMOTE[job.remote_policy] && text(REMOTE[job.remote_policy]), JOB_TYPE[job.job_type] && text(JOB_TYPE[job.job_type])];

  return (
    <>
      <PageTitle
        back={back}
        lead={facts.filter(Boolean).join(', ')}
        actions={
          <>
            <label className="flex items-center gap-3">
              <span className="font-semibold">{text({ en: 'Status', fr: 'Statut' })}</span>
              <select value={job.status} onChange={(event) => void setStatus(event.target.value)} className={`${FIELD} h-11 w-36 py-0`}>
                {Object.entries(JOB_STATUS).map(([id, label]) => (
                  <option key={id} value={id}>
                    {text(label)}
                  </option>
                ))}
              </select>
            </label>
            <button type="button" onClick={() => setEditing(true)} className={SECONDARY}>
              {text({ en: 'Edit', fr: 'Modifier' })}
            </button>
            <button type="button" onClick={() => setDeleting(true)} className={SECONDARY}>
              {text({ en: 'Delete', fr: 'Supprimer' })}
            </button>
          </>
        }
      >
        {job.title}
      </PageTitle>

      <div className="grid gap-x-14 gap-y-10 lg:grid-cols-2">
        <section aria-labelledby="criteria-title">
          <h2 id="criteria-title" className="text-xl font-semibold">
            {text({ en: 'What the person must be able to do', fr: 'Ce que la personne doit savoir faire' })}
          </h2>
          {job.required_skills.length > 0 ? (
            <ol className="mt-4 border-t border-site-line">
              {job.required_skills.map((criterion) => (
                <li key={criterion} className="border-b border-site-line py-3 text-lg">
                  {criterion}
                </li>
              ))}
            </ol>
          ) : (
            <div className="mt-4 border-t border-site-line pt-4">
              <p className="text-site-muted">
                {text({ en: 'Nothing yet. Without criteria, reviewers have nothing to look for.', fr: 'Rien pour l’instant. Sans critères, il n’y a rien à chercher pendant la revue.' })}
              </p>
              <button type="button" onClick={() => setEditing(true)} className={`${SECONDARY} mt-4`}>
                {text({ en: 'Add criteria', fr: 'Ajouter des critères' })}
              </button>
            </div>
          )}
        </section>
        <section aria-labelledby="description-title">
          <h2 id="description-title" className="text-xl font-semibold">
            {text({ en: 'Description', fr: 'Description' })}
          </h2>
          <p className="mt-4 max-w-prose whitespace-pre-wrap break-words leading-relaxed">{job.description}</p>
        </section>
      </div>

      <section aria-labelledby="guide-title" className="mt-16">
        <h2 id="guide-title" className="mb-4 text-2xl font-semibold">
          {text({ en: 'Interview guide', fr: 'Guide d’entretien' })}
        </h2>
        <InterviewGuide key={job.required_skills.join('|')} jobId={job.id} />
      </section>

      <section aria-labelledby="applicants-title" className="mt-16">
        <div className="mb-8 flex flex-wrap items-start justify-between gap-4">
          <h2 id="applicants-title" className="text-2xl font-semibold">
            {text({ en: 'Applicants', fr: 'Candidatures' })}
          </h2>
          <AddApplicant jobId={job.id} onAdded={() => setChanges(changes + 1)} />
        </div>
        <ApplicationBoard jobId={job.id} refresh={changes} />
      </section>

      <ConfirmDialog
        isOpen={deleting}
        onClose={() => setDeleting(false)}
        onConfirm={remove}
        destructive
        variant="danger"
        title={text({ en: `Delete ${job.title}?`, fr: `Supprimer ${job.title} ?` })}
        description={text({
          en: 'This also deletes its applications, the evidence and the decisions on record. It cannot be undone. To keep them, set the status to Closed.',
          fr: 'Cela supprime aussi les candidatures, les preuves et les décisions enregistrées. C’est définitif. Pour les garder, choisissez le statut Fermé.',
        })}
        confirmLabel={text({ en: 'Delete job', fr: 'Supprimer le poste' })}
        cancelLabel={text({ en: 'Keep it', fr: 'Garder' })}
      />
    </>
  );
}
