'use client';

import { useState, type FormEvent } from 'react';
import { Plus, X } from 'lucide-react';
import { useText } from '@/hooks/use-text';
import { JOB_TYPE, REMOTE } from '@/lib/jobs';
import type { JobTypes } from '@/services/api/types';
import { errorText, Failure, Field, FIELD, FOCUS, PRIMARY, SECONDARY } from './ui';

export type JobValues = Required<Pick<JobTypes.JobCreateRequest, 'title' | 'description' | 'required_skills'>> &
  Pick<JobTypes.JobCreateRequest, 'department' | 'location' | 'remote_policy' | 'job_type'>;

type Props = { job?: JobTypes.JobDetail; submitLabel: string; onSubmit: (values: JobValues) => Promise<void>; onCancel: () => void };

const clean = (values: string[]) => Array.from(new Set(values.map((value) => value.trim()).filter(Boolean)));

export function JobForm({ job, submitLabel, onSubmit, onCancel }: Props) {
  const text = useText();
  const [criteria, setCriteria] = useState<string[]>(job?.required_skills.length ? job.required_skills : ['', '', '']);
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const value = (name: string) => String(form.get(name) ?? '').trim();
    setBusy(true);
    setFailure(null);
    try {
      await onSubmit({
        title: value('title'),
        description: value('description'),
        department: value('department') || null,
        location: value('location') || null,
        remote_policy: value('remote_policy'),
        // The API fixes the type of contract when the job is created.
        ...(job ? {} : { job_type: value('job_type') }),
        required_skills: clean(criteria),
      });
    } catch (error) {
      setFailure(errorText(error));
      setBusy(false);
    }
  };

  return (
    <form onSubmit={submit} className="max-w-2xl space-y-8">
      <Field label={text({ en: 'Job title', fr: 'Intitulé du poste' })}>
        <input name="title" required maxLength={255} defaultValue={job?.title} className={`${FIELD} h-11`} />
      </Field>

      <fieldset>
        <legend className="font-semibold">{text({ en: 'What the person must be able to do', fr: 'Ce que la personne doit savoir faire' })}</legend>
        <p className="mt-0.5 text-[0.95rem] text-site-muted">
          {text({
            en: 'One per line. Reviewers look for evidence of each one, so write things a person can show: “Runs PostgreSQL in production”.',
            fr: 'Un par ligne. On cherchera une preuve pour chacun : écrivez ce qu’une personne peut montrer, par exemple « Exploite PostgreSQL en production ».',
          })}
        </p>
        <ol className="mt-3 space-y-2">
          {criteria.map((criterion, index) => (
            <li key={index} className="flex gap-2">
              <input
                value={criterion}
                maxLength={200}
                aria-label={text({ en: `Criterion ${index + 1}`, fr: `Critère ${index + 1}` })}
                onChange={(event) => setCriteria(criteria.map((old, i) => (i === index ? event.target.value : old)))}
                className={`${FIELD} h-11`}
              />
              <button
                type="button"
                onClick={() => setCriteria(criteria.filter((_, i) => i !== index))}
                aria-label={text({ en: `Remove criterion ${index + 1}`, fr: `Retirer le critère ${index + 1}` })}
                className={`inline-flex h-11 w-11 shrink-0 items-center justify-center rounded-md text-site-muted hover:bg-site-panel ${FOCUS}`}
              >
                <X className="h-5 w-5" aria-hidden="true" />
              </button>
            </li>
          ))}
        </ol>
        <button type="button" onClick={() => setCriteria([...criteria, ''])} className={`${SECONDARY} mt-3`}>
          <Plus className="h-4 w-4" aria-hidden="true" />
          {text({ en: 'Add a criterion', fr: 'Ajouter un critère' })}
        </button>
      </fieldset>

      <Field label={text({ en: 'Description', fr: 'Description' })}>
        <textarea name="description" required rows={8} defaultValue={job?.description} className={FIELD} />
      </Field>

      <div className="grid gap-6 sm:grid-cols-2">
        <Field label={text({ en: 'Department', fr: 'Service' })}>
          <input name="department" maxLength={255} defaultValue={job?.department ?? ''} className={`${FIELD} h-11`} />
        </Field>
        <Field label={text({ en: 'Location', fr: 'Lieu' })}>
          <input name="location" maxLength={255} defaultValue={job?.location ?? ''} className={`${FIELD} h-11`} />
        </Field>
        <Field label={text({ en: 'Where the work happens', fr: 'Mode de travail' })}>
          <select name="remote_policy" defaultValue={job?.remote_policy ?? 'onsite'} className={`${FIELD} h-11 py-0`}>
            {Object.entries(REMOTE).map(([id, label]) => (
              <option key={id} value={id}>
                {text(label)}
              </option>
            ))}
          </select>
        </Field>
        {!job && (
          <Field label={text({ en: 'Contract', fr: 'Contrat' })}>
            <select name="job_type" className={`${FIELD} h-11 py-0`}>
              {Object.entries(JOB_TYPE).map(([id, label]) => (
                <option key={id} value={id}>
                  {text(label)}
                </option>
              ))}
            </select>
          </Field>
        )}
      </div>

      {failure && <Failure message={failure} />}
      <div className="flex gap-3">
        <button type="submit" disabled={busy} className={PRIMARY}>
          {submitLabel}
        </button>
        <button type="button" onClick={onCancel} className={SECONDARY}>
          {text({ en: 'Cancel', fr: 'Annuler' })}
        </button>
      </div>
    </form>
  );
}
