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

const RULE = {
  name: 'the same name',
  other_name: 'which gives your word as another name',
  name_without_qualifier: 'the same name, without the words in brackets',
  airos_alias: 'a spelling that AIROS knows',
};
const SOURCE = { esco: 'ESCO', onet: 'O*NET® database' };

function StandardName({ match }: { match: ResumeTypes.SkillMatch }) {
  if (match.rule === 'none') return <>No standard name found.</>;
  if (match.rule === 'ambiguous') return <>{match.count} standard skills have this name, so none was chosen.</>;
  return (
    <>
      {match.rule === 'other_name' ? 'Listed under:' : 'Standard name:'}{' '}
      {match.source === 'esco' ? (
        <a href={`http://data.europa.eu/esco/skill/${match.id}`} target="_blank" rel="noreferrer" className="font-medium underline underline-offset-2">
          {match.name}
        </a>
      ) : (
        <span className="font-medium">{match.name}</span>
      )}{' '}
      ({SOURCE[match.source]} {match.version}, {RULE[match.rule]})
    </>
  );
}

/** Both sources ask for these words. */
function Credits({ claims }: { claims: Claim[] }) {
  const versions = (source: 'esco' | 'onet') =>
    Array.from(new Set(claims.flatMap(({ skill_match: m }) => (m && 'source' in m && m.source === source ? [m.version] : []))));
  const [esco, onet] = [versions('esco'), versions('onet')];
  if (!esco.length && !onet.length) return null;
  return (
    <p className="text-xs text-gray-600 dark:text-gray-400">
      A standard name helps compare skills. It is not proof of one. If it is wrong, correct the wording above it.
      {esco.length > 0 && ' This service uses the ESCO classification of the European Commission.'}
      {onet.length > 0 &&
        ` This page includes information from the O*NET ${onet.join(', ')} Database by the U.S. Department of Labor, Employment and Training Administration (USDOL/ETA), used under the CC BY 4.0 license. O*NET® is a trademark of USDOL/ETA. AIROS has modified some of this information. USDOL/ETA has not approved, endorsed, or tested these modifications.`}
    </p>
  );
}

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
      <Credits claims={claims} />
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
          {claim.skill_match && (
            <p className="mt-1 break-words text-sm text-gray-600 dark:text-gray-300">
              <StandardName match={claim.skill_match} />
            </p>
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
