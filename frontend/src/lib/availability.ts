/**
 * Canonical product availability registry (frontend projection).
 *
 * Keep in sync with docs/engineering/FEATURE_REGISTRY.md. Never advertise a
 * capability as available unless its status here is "verified" or "pilot".
 *
 * implemented — code exists, end-to-end behaviour not verified
 * verified    — checked against acceptance criteria with recorded evidence
 * pilot       — limited, manually approved use
 * planned     — roadmap only, no working feature
 * blocked     — cannot ship until a named blocker is resolved
 * deprecated  — kept for compatibility, no new use
 */
export type Availability =
  | 'implemented'
  | 'verified'
  | 'pilot'
  | 'planned'
  | 'blocked'
  | 'deprecated';

export type ProductEntry = {
  id: string;
  name: string;
  summary: string;
  status: Availability;
  note?: string;
};

export const STATUS_LABEL: Record<Availability, string> = {
  implemented: 'In development — not yet verified',
  verified: 'Verified',
  pilot: 'Pilot access',
  planned: 'Planned',
  blocked: 'Blocked',
  deprecated: 'Deprecated',
};

export const PRODUCT_AVAILABILITY: ProductEntry[] = [
  {
    id: 'hire',
    name: 'AIROS Hire',
    summary: 'Requisitions, applications, evidence review and structured interviews.',
    status: 'implemented',
    note: 'Employer workspace exists. End-to-end verification with a real tenant is pending.',
  },
  {
    id: 'assess',
    name: 'AIROS Assess',
    summary: 'Repository-based technical assessment with human review.',
    status: 'blocked',
    note: 'Candidate code execution is disabled until an isolated runner is in place. Submissions are stored; no score is produced.',
  },
  {
    id: 'jobs',
    name: 'AIROS Jobs',
    summary: 'Opportunity discovery with source, freshness and salary shown when known.',
    status: 'implemented',
    note: 'Only manually added or permitted sources. Online applications are not open yet.',
  },
  {
    id: 'career',
    name: 'AIROS Career',
    summary: 'Private candidate workspace: profile, evidence, applications, preparation.',
    status: 'planned',
    note: 'Resume review is in development. The rest of the workspace is not built yet.',
  },
  {
    id: 'passport',
    name: 'AIROS Passport',
    summary: 'Candidate-controlled, portable proof of skills and credentials.',
    status: 'planned',
  },
  {
    id: 'learn',
    name: 'AIROS Learn',
    summary: 'Learning pathways mapped to real role requirements.',
    status: 'planned',
  },
  {
    id: 'workforce',
    name: 'AIROS Workforce',
    summary: 'Task-level workforce planning with human and AI capacity.',
    status: 'planned',
  },
  {
    id: 'market',
    name: 'AIROS Market',
    summary: 'Aggregate labour-market signals from permitted sources.',
    status: 'planned',
  },
];

export function isAdvertisedAvailable(status: Availability): boolean {
  return status === 'verified' || status === 'pilot';
}
