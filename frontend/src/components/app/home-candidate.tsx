'use client';

import { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { useText } from '@/hooks/use-text';
import { asDate } from '@/lib/applications';
import { api } from '@/services/api/client';
import type { ResumeTypes } from '@/services/api/types';
import { useLocaleStore } from '@/stores/locale-choice';
import { errorText, Failure, FOCUS, PageTitle, PRIMARY, Rows } from './ui';

export function CandidateHome({ name }: { name: string }) {
  const text = useText();
  const locale = useLocaleStore((state) => state.locale);
  const [documents, setDocuments] = useState<ResumeTypes.Document[] | null>(null);
  const [failure, setFailure] = useState<string | null>(null);

  const load = useCallback(async () => {
    setFailure(null);
    try {
      setDocuments((await api.resumes.list()).data);
    } catch (error) {
      setFailure(errorText(error));
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  if (failure) return <Failure message={failure} onRetry={load} />;
  if (!documents) return <Rows />;

  return (
    <>
      <PageTitle
        lead={
          documents.length > 0
            ? text({ en: 'Open a resume to check every claim against the sentence it came from.', fr: 'Ouvrez un CV pour vérifier chaque acquis avec la phrase dont il vient.' })
            : text({
                en: 'Add your resume. You see every claim next to the sentence it came from, and you correct what is wrong.',
                fr: 'Ajoutez votre CV. Vous voyez chaque acquis à côté de la phrase dont il vient, et vous corrigez ce qui est faux.',
              })
        }
        actions={
          <Link href="/dashboard/my-resume" className={PRIMARY}>
            {documents.length > 0 ? text({ en: 'Open my resume', fr: 'Ouvrir mon CV' }) : text({ en: 'Add my resume', fr: 'Ajouter mon CV' })}
          </Link>
        }
      >
        {name}
      </PageTitle>
      {documents.length > 0 && (
        <ul className="border-t border-site-line">
          {documents.map((document) => (
            <li key={document.id} className="border-b border-site-line">
              <Link href="/dashboard/my-resume" className={`flex min-h-16 flex-wrap items-center justify-between gap-x-6 py-3 hover:bg-site-panel sm:px-2 ${FOCUS}`}>
                <span className="min-w-0 break-all text-lg font-semibold">{document.file_name}</span>
                <span className="text-site-muted">{asDate(document.created_at).toLocaleDateString(locale, { dateStyle: 'medium' })}</span>
              </Link>
            </li>
          ))}
        </ul>
      )}
      <p className="mt-8 max-w-prose text-site-muted">
        {text({ en: 'Only you can open this. Employers cannot see your resume or your claims.', fr: 'Vous seul y avez accès. Les employeurs ne voient ni votre CV ni vos acquis.' })}
      </p>
    </>
  );
}
