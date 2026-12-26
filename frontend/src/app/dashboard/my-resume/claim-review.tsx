'use client';

import { useState } from 'react';
import { Badge, Button, Card, useToast } from '@/components';
import { api } from '@/services/api/client';
import type { ResumeTypes } from '@/services/api/types';

type Claim = ResumeTypes.Claim;

const KINDS: [Claim['kind'], string][] = [
  ['experience', 'Experience'],
  ['skill', 'Skills'],
  ['project', 'Projects'],
  ['education', 'Education'],
  ['credential', 'Credentials'],
  ['language', 'Languages'],
];

const EVIDENCE: Record<Claim['evidence_status'], { label: string; variant: 'success' | 'warning' | 'danger' }> = {
  quoted: { label: 'Stated in your resume', variant: 'success' },
  inferred: { label: 'Not stated directly. Please check', variant: 'warning' },
  unsupported: { label: 'Not found in your resume', variant: 'danger' },
};

const REVIEWED: Record<Claim['review_status'], string> = {
  pending: '',
  accepted: 'You confirmed this',
  corrected: 'You corrected this',
  rejected: 'You rejected this',
};

/** Every claim starts undecided. Only the owner's choice changes that. */
export function ClaimReview({
  documentId,
  claims,
  onReviewed,
}: {
  documentId: string;
  claims: Claim[];
  onReviewed: (claim: Claim) => void;
}) {
  const left = claims.filter((c) => c.review_status === 'pending').length;
  return (
    <div className="space-y-6">
      <p className="text-sm text-gray-600 dark:text-gray-300">
        {left === 0
          ? `You have checked all ${claims.length} claims.`
          : `${left} of ${claims.length} claims still need your decision. An AI model wrote them, so check each one against the quote.`}
      </p>
      {KINDS.map(([kind, title]) => {
        const group = claims.filter((c) => c.kind === kind);
        if (group.length === 0) return null;
        return (
          <section key={kind} aria-labelledby={`claims-${kind}`}>
            <h3 id={`claims-${kind}`} className="mb-2 font-semibold text-gray-900 dark:text-white">
              {title}
            </h3>
            <Card>
              <ul className="divide-y divide-gray-200 dark:divide-surface-700">
                {group.map((claim) => (
                  <ClaimRow key={claim.id} documentId={documentId} claim={claim} onReviewed={onReviewed} />
                ))}
              </ul>
            </Card>
          </section>
        );
      })}
    </div>
  );
}

function ClaimRow({
  documentId,
  claim,
  onReviewed,
}: {
  documentId: string;
  claim: Claim;
  onReviewed: (claim: Claim) => void;
}) {
  const { push } = useToast();
  const [saving, setSaving] = useState(false);
  const [draft, setDraft] = useState<string | null>(null);
  const name = claim.corrected_label ?? claim.label;
  const evidence = EVIDENCE[claim.evidence_status];
  const context = [claim.organization, claim.period].filter(Boolean).join(', ');

  const save = async (review: ResumeTypes.ClaimReview) => {
    setSaving(true);
    try {
      onReviewed(await api.resumes.reviewClaim(documentId, claim.id, review));
      setDraft(null);
    } catch (error) {
      push('error', error instanceof Error ? error.message : 'Your decision was not saved.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <li className="space-y-3 p-4">
      <div className="flex flex-wrap items-start justify-between gap-x-4 gap-y-2">
        <div className="min-w-0">
          <p className={claim.review_status === 'rejected' ? 'font-medium text-gray-500 line-through' : 'font-medium text-gray-900 dark:text-white'}>
            {name}
          </p>
          {context && <p className="text-sm text-gray-600 dark:text-gray-300">{context}</p>}
          {claim.corrected_label && (
            <p className="text-xs text-gray-600 dark:text-gray-400">The AI model wrote: {claim.label}</p>
          )}
        </div>
        <Badge variant={evidence.variant}>{evidence.label}</Badge>
      </div>
      <blockquote className="border-l-2 border-gray-300 pl-3 text-sm text-gray-700 dark:border-surface-600 dark:text-gray-300">
        {claim.quote}
      </blockquote>

      {draft === null ? (
        <div className="flex flex-wrap items-center gap-2">
          {claim.review_status !== 'accepted' && (
            <Button size="sm" variant="secondary" disabled={saving} aria-label={`Confirm ${claim.label}`} onClick={() => void save({ decision: 'accepted' })}>
              Confirm
            </Button>
          )}
          <Button size="sm" variant="secondary" disabled={saving} aria-label={`Correct ${claim.label}`} onClick={() => setDraft(name)}>
            Correct
          </Button>
          {claim.review_status !== 'rejected' && (
            <Button size="sm" variant="ghost" disabled={saving} aria-label={`Reject ${claim.label}`} onClick={() => void save({ decision: 'rejected' })}>
              Reject
            </Button>
          )}
          <span role="status" className="text-sm text-gray-600 dark:text-gray-400">
            {REVIEWED[claim.review_status]}
          </span>
        </div>
      ) : (
        <form
          className="flex flex-wrap items-end gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            void save({ decision: 'corrected', corrected_label: draft.trim() });
          }}
        >
          <label className="min-w-0 flex-1 text-sm text-gray-700 dark:text-gray-200">
            Correct wording
            <input
              autoFocus
              value={draft}
              maxLength={200}
              onChange={(e) => setDraft(e.target.value)}
              className="mt-1 block h-9 w-full rounded-lg border border-gray-300 bg-white px-3 text-sm text-gray-900 focus:outline-none focus-visible:ring-2 focus-visible:ring-blue-500 dark:border-surface-600 dark:bg-surface-800 dark:text-white"
            />
          </label>
          <Button size="sm" type="submit" loading={saving} disabled={!draft.trim()}>
            Save
          </Button>
          <Button size="sm" variant="ghost" onClick={() => setDraft(null)}>
            Back
          </Button>
        </form>
      )}
    </li>
  );
}
