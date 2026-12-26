'use client';

import { useCallback, useEffect, useState } from 'react';
import { FileText, Trash2 } from 'lucide-react';
import {
  Badge,
  Button,
  Card,
  ConfirmDialog,
  ErrorState,
  FileUpload,
  Loading,
  Unavailable,
  useToast,
} from '@/components';
import { api } from '@/services/api/client';
import type { ResumeTypes } from '@/services/api/types';
import { cn } from '@/lib/utils';
import { useLocaleStore } from '@/stores/locale-store';
import { ClaimReview } from './claim-review';

const POLL_MS = 3000;
const WAITING_POLL_MS = 30_000;
const ACTIVE = ['queued', 'running'];

const message = (error: unknown) =>
  error instanceof Error ? error.message : 'Something went wrong. Please try again.';

export default function MyResumePage() {
  const { push } = useToast();
  const locale = useLocaleStore((s) => s.locale);
  const [documents, setDocuments] = useState<ResumeTypes.Document[] | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const [detail, setDetail] = useState<ResumeTypes.DocumentDetail | null>(null);
  const [brain, setBrain] = useState<{ available: boolean; reason: string | null } | null>(null);
  const [failure, setFailure] = useState<string | null>(null);
  const [busy, setBusy] = useState<'upload' | 'extract' | 'cancel' | 'delete' | null>(null);
  const [agreed, setAgreed] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [uploads, setUploads] = useState(0);

  const loadList = useCallback(async () => {
    setFailure(null);
    try {
      const list = (await api.resumes.list()).data;
      setDocuments(list);
      setSelected((current) =>
        current && list.some((d) => d.id === current) ? current : (list[0]?.id ?? null),
      );
    } catch (error) {
      setFailure(message(error));
    }
  }, []);

  useEffect(() => {
    void loadList();
    api.brain.status().then(setBrain, (e) => setBrain({ available: false, reason: message(e) }));
  }, [loadList]);

  useEffect(() => {
    setDetail(null);
    setAgreed(false);
    if (!selected) return;
    let stale = false;
    api.resumes.get(selected).then(
      (d) => !stale && setDetail(d),
      (e) => !stale && setFailure(message(e)),
    );
    return () => {
      stale = true;
    };
  }, [selected]);

  const extraction = detail?.extraction ?? null;
  const working = extraction !== null && ACTIVE.includes(extraction.status);

  // Follow a running extraction. A failed poll is retried, never read as a result.
  useEffect(() => {
    if (!detail || !extraction || !working) return;
    let stale = false;
    const timer = setTimeout(async () => {
      try {
        const next = await api.resumes.getExtraction(detail.id, extraction.id);
        const full = ACTIVE.includes(next.status)
          ? { ...detail, extraction: next }
          : await api.resumes.get(detail.id);
        if (!stale) setDetail(full);
      } catch {
        if (!stale) setDetail({ ...detail });
      }
    }, extraction.waiting_until ? WAITING_POLL_MS : POLL_MS);
    return () => {
      stale = true;
      clearTimeout(timer);
    };
  }, [detail, extraction, working]);

  const run = async (name: NonNullable<typeof busy>, action: () => Promise<void>) => {
    setBusy(name);
    try {
      await action();
    } catch (error) {
      push('error', message(error));
    } finally {
      setBusy(null);
    }
  };

  const upload = (file: File) =>
    run('upload', async () => {
      const document = await api.resumes.upload(file);
      await loadList();
      setSelected(document.id);
    }).finally(() => setUploads((n) => n + 1));

  const extract = (id: string) =>
    run('extract', async () => {
      const started = await api.resumes.startExtraction(id);
      setDetail((d) => (d?.id === id ? { ...d, extraction: started, claims: [] } : d));
      setAgreed(false);
    });

  const cancel = (id: string, extractionId: string) =>
    run('cancel', async () => {
      await api.resumes.cancelExtraction(id, extractionId);
      const next = await api.resumes.get(id);
      setDetail((d) => (d?.id === id ? next : d));
    });

  const remove = (id: string) =>
    run('delete', async () => {
      const result = await api.resumes.remove(id);
      push(result.remaining_copies ? 'warning' : 'success', result.message, 10_000);
      setConfirmDelete(false);
      await loadList();
    });

  const onReviewed = (claim: ResumeTypes.Claim) =>
    setDetail((d) => d && { ...d, claims: d.claims.map((c) => (c.id === claim.id ? claim : c)) });

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <header>
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white">My resume</h1>
        <p className="mt-1 max-w-2xl text-sm text-gray-600 dark:text-gray-300">
          Turn your resume into claims you have checked yourself. Only you can see this page. An
          employer sees a claim only if you share it on the Sharing page, and never the document.
        </p>
      </header>

      {failure && <ErrorState title="Your resumes could not be loaded" description={failure} onRetry={loadList} />}
      {!documents && !failure && <Loading />}

      {documents && (
        <div className="grid gap-6 lg:grid-cols-[18rem_1fr]">
          <aside className="space-y-4">
            {documents.length > 0 && (
              <ul className="space-y-2" aria-label="Your documents">
                {documents.map((d) => (
                  <li key={d.id}>
                    <button
                      type="button"
                      onClick={() => setSelected(d.id)}
                      aria-current={d.id === selected ? 'true' : undefined}
                      className={cn(
                        'flex w-full items-center gap-3 rounded-lg border px-3 py-2.5 text-left text-sm focus:outline-none focus-visible:ring-2 focus-visible:ring-blue-500',
                        d.id === selected
                          ? 'border-blue-600 bg-blue-50 text-blue-900 dark:border-brand-400 dark:bg-brand-500/10 dark:text-brand-100'
                          : 'border-gray-200 bg-white text-gray-700 hover:bg-gray-50 dark:border-surface-700 dark:bg-surface-900 dark:text-gray-200 dark:hover:bg-surface-800',
                      )}
                    >
                      <FileText className="h-4 w-4 shrink-0" aria-hidden="true" />
                      <span className="min-w-0">
                        <span className="block truncate font-medium">{d.file_name}</span>
                        <span className="block text-xs text-gray-600 dark:text-gray-400">
                          {new Date(d.created_at).toLocaleDateString(locale)}
                        </span>
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
            )}
            <FileUpload
              key={uploads}
              accept=".pdf,.docx,.txt"
              maxFiles={1}
              disabled={busy === 'upload'}
              onFilesSelected={(files) => files[0] && void upload(files[0])}
              label={busy === 'upload' ? 'Uploading…' : 'Add a resume'}
              description="PDF, DOCX or plain text, up to 10 MB"
            />
          </aside>

          <section aria-live="polite" className="min-w-0 space-y-4">
            {!selected && (
              <Card padding="lg">
                <p className="text-sm text-gray-600 dark:text-gray-300">
                  Add a resume to begin. Nothing is sent to an AI service until you agree to it.
                </p>
              </Card>
            )}
            {selected && !detail && !failure && <Loading />}
            {detail && (
              <>
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <h2 className="min-w-0 truncate text-lg font-semibold text-gray-900 dark:text-white">
                    {detail.file_name}
                  </h2>
                  <Button
                    size="sm"
                    variant="ghost"
                    leftIcon={<Trash2 className="h-4 w-4" />}
                    onClick={() => setConfirmDelete(true)}
                  >
                    Delete
                  </Button>
                </div>

                {detail.text_status === 'no_text' && (
                  <Card padding="lg">
                    <p className="text-sm text-gray-700 dark:text-gray-200">
                      This file opens but contains no text. It is probably a scan. Upload a PDF exported from your word
                      processor, or a DOCX.
                    </p>
                  </Card>
                )}

                {working && extraction && (
                  <Card padding="lg">
                    <div className="flex flex-wrap items-center justify-between gap-3">
                      <div>
                        <p className="font-medium text-gray-900 dark:text-white">
                          {extraction.waiting_until
                            ? 'The AI service is busy'
                            : extraction.status === 'queued'
                              ? 'Waiting for the AI service'
                              : 'Reading your resume'}
                        </p>
                        <p className="mt-1 text-sm text-gray-600 dark:text-gray-300">
                          {extraction.waiting_until &&
                            `It will try again on ${new Date(extraction.waiting_until).toLocaleString(locale, { dateStyle: 'medium', timeStyle: 'short' })}. `}
                          {extraction.error ?? 'You can leave this page. The result will be here when you come back.'}
                        </p>
                      </div>
                      <Button
                        size="sm"
                        variant="secondary"
                        loading={busy === 'cancel'}
                        onClick={() => void cancel(detail.id, extraction.id)}
                      >
                        Stop
                      </Button>
                    </div>
                  </Card>
                )}

                {extraction?.status === 'failed' && (
                  <Card padding="lg" className="border-red-300 dark:border-red-500/40">
                    <p className="font-medium text-gray-900 dark:text-white">The extraction did not work</p>
                    <p className="mt-1 text-sm text-gray-600 dark:text-gray-300">{extraction.error}</p>
                  </Card>
                )}

                {detail.claims.length > 0 && (
                  <ClaimReview key={extraction?.id} documentId={detail.id} claims={detail.claims} onReviewed={onReviewed} />
                )}
                {extraction?.status === 'succeeded' && detail.claims.length === 0 && (
                  <Card padding="lg">
                    <p className="text-sm text-gray-700 dark:text-gray-200">
                      The AI service found no claim it could support with a quote from this document.
                    </p>
                  </Card>
                )}

                {!working &&
                  detail.text_status === 'extracted' &&
                  extraction?.status !== 'succeeded' &&
                  (brain && !brain.available ? (
                    <Unavailable
                      title="AI extraction is not available"
                      description={`${brain.reason ?? ''} Your document is saved and you can delete it at any time.`}
                    />
                  ) : (
                    <Card padding="lg">
                      <h3 className="font-semibold text-gray-900 dark:text-white">Find the claims in this resume</h3>
                      <p className="mt-2 text-sm text-gray-600 dark:text-gray-300">
                        The text is sent to an AI service. Email addresses, phone numbers and links are removed first.
                        Your name, employers and street address can remain. The service keeps a copy that AIROS cannot
                        delete yet.
                      </p>
                      <label className="mt-4 flex items-start gap-3 text-sm text-gray-800 dark:text-gray-100">
                        <input
                          type="checkbox"
                          checked={agreed}
                          onChange={(e) => setAgreed(e.target.checked)}
                          className="mt-0.5 h-4 w-4 rounded border-gray-300"
                        />
                        I agree to send the text of this resume for AI processing.
                      </label>
                      <Button
                        className="mt-4"
                        disabled={!agreed || !brain}
                        loading={busy === 'extract'}
                        onClick={() => void extract(detail.id)}
                      >
                        Find claims
                      </Button>
                    </Card>
                  ))}
                {extraction?.status === 'cancelled' && <Badge variant="default">The last extraction was stopped</Badge>}
              </>
            )}
          </section>
        </div>
      )}

      <ConfirmDialog
        isOpen={confirmDelete && detail !== null}
        onClose={() => setConfirmDelete(false)}
        onConfirm={() => (detail ? remove(detail.id) : undefined)}
        title="Delete this resume?"
        description="The file, its text and every claim are erased from AIROS. This cannot be undone."
        confirmLabel="Delete resume"
        loading={busy === 'delete'}
        destructive
      />
    </div>
  );
}
