import type { Text } from '@/lib/registry';
import type { ApplicationTypes } from '@/services/api/types';

type Stage = ApplicationTypes.Stage;

export const STAGE: Record<Stage, Text> = {
  applied: { en: 'Applied', fr: 'Reçue' },
  screening: { en: 'Screening', fr: 'Présélection' },
  interview: { en: 'Interview', fr: 'Entretien' },
  offer: { en: 'Offer', fr: 'Offre' },
  hired: { en: 'Hired', fr: 'Embauche' },
  rejected: { en: 'Rejected', fr: 'Refus' },
};

export const OPEN_STAGES: Stage[] = ['applied', 'screening', 'interview', 'offer'];
export const CLOSED_STAGES: Stage[] = ['hired', 'rejected'];
export const ALL_STAGES: Stage[] = [...OPEN_STAGES, ...CLOSED_STAGES];

const DECIDED: Stage[] = ['offer', 'hired', 'rejected'];

/** Same rule as `needs_decision` in the API, which enforces it. */
export const needsDecision = (from: Stage, to: Stage) => from !== to && (DECIDED.includes(from) || DECIDED.includes(to));

export const SOURCE: Record<ApplicationTypes.Source, Text> = {
  resume: { en: 'Resume', fr: 'CV' },
  work_sample: { en: 'Work sample', fr: 'Travail réalisé' },
  interview: { en: 'Interview', fr: 'Entretien' },
  reference: { en: 'Reference', fr: 'Référence' },
  other: { en: 'Other', fr: 'Autre' },
};

/** The API sends UTC without a zone. */
export const asDate = (value: string) => new Date(/Z|[+-]\d\d:\d\d$/.test(value) ? value : `${value}Z`);

export const daysSince = (value: string) => Math.max(0, Math.floor((Date.now() - asDate(value).getTime()) / 86_400_000));

export const waiting = (days: number): Text =>
  days === 0
    ? { en: 'Today', fr: 'Aujourd’hui' }
    : { en: `${days} ${days === 1 ? 'day' : 'days'}`, fr: `${days} ${days === 1 ? 'jour' : 'jours'}` };
