'use client';

import { useEffect, useState } from 'react';
import { useToast } from '@/components/ui/toast';
import { useDebounce } from '@/hooks';
import { useText } from '@/hooks/use-text';
import { api } from '@/services/api/client';
import { errorText, FIELD, FOCUS, SECONDARY } from './ui';

type Person = { id: string; full_name: string; email: string };

/** Adds someone who is already a candidate in this workspace. */
export function AddApplicant({ jobId, onAdded }: { jobId: string; onAdded: () => void }) {
  const text = useText();
  const { push } = useToast();
  const [open, setOpen] = useState(false);
  const [search, setSearch] = useState('');
  const [people, setPeople] = useState<Person[] | null>(null);
  const [busy, setBusy] = useState(false);
  const query = useDebounce(search.trim(), 250);

  useEffect(() => {
    if (!open) return;
    let stale = false;
    api.candidates.list({ page_size: '8', ...(query ? { search: query } : {}) }).then(
      (list) => !stale && setPeople(list.data),
      (error) => !stale && push('error', errorText(error)),
    );
    return () => {
      stale = true;
    };
  }, [open, query, push]);

  const add = async (person: Person) => {
    setBusy(true);
    try {
      await api.applications.add(person.id, jobId);
      setOpen(false);
      setSearch('');
      onAdded();
    } catch (error) {
      push('error', errorText(error));
    } finally {
      setBusy(false);
    }
  };

  if (!open) {
    return (
      <button type="button" onClick={() => setOpen(true)} className={SECONDARY}>
        {text({ en: 'Add an applicant', fr: 'Ajouter une candidature' })}
      </button>
    );
  }

  return (
    <div className="w-full max-w-md rounded-lg border border-site-line p-4">
      <label className="block">
        <span className="font-semibold">{text({ en: 'Find a candidate by name or email', fr: 'Trouver un candidat par nom ou e-mail' })}</span>
        <input type="search" autoFocus value={search} onChange={(event) => setSearch(event.target.value)} className={`${FIELD} mt-1.5 h-11`} />
      </label>
      <ul className="mt-3">
        {people?.map((person) => (
          <li key={person.id}>
            <button type="button" disabled={busy} onClick={() => void add(person)} className={`min-h-11 w-full rounded-md px-2 py-1.5 text-left hover:bg-site-panel ${FOCUS}`}>
              <span className="block font-semibold">{person.full_name}</span>
              <span className="block truncate text-[0.95rem] text-site-muted">{person.email}</span>
            </button>
          </li>
        ))}
        {people?.length === 0 && <li className="px-2 py-2 text-site-muted">{text({ en: 'Nobody found. Add the person under Candidates first.', fr: 'Personne. Ajoutez d’abord la personne dans Candidats.' })}</li>}
      </ul>
      <button type="button" onClick={() => setOpen(false)} className={`${SECONDARY} mt-3`}>
        {text({ en: 'Cancel', fr: 'Annuler' })}
      </button>
    </div>
  );
}
