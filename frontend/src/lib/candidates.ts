import type { Text } from '@/lib/registry';

const STATUS: Record<string, Text> = {
  new: { en: 'New', fr: 'Nouveau' },
  contacted: { en: 'Contacted', fr: 'Contacté' },
  screening: { en: 'Screening', fr: 'Présélection' },
  interviewing: { en: 'Interviewing', fr: 'En entretien' },
  offer: { en: 'Offer', fr: 'Offre' },
  hired: { en: 'Hired', fr: 'Embauché' },
  rejected: { en: 'Rejected', fr: 'Refusé' },
  withdrawn: { en: 'Withdrawn', fr: 'Désisté' },
};

export const ALL_STATUSES = Object.keys(STATUS);

/** The API refuses the others here: they follow a decision recorded in a review. */
export const OPEN_STATUSES = ['new', 'contacted', 'screening', 'interviewing', 'withdrawn'];

export const statusName = (status: string): Text => STATUS[status] ?? { en: status, fr: status };

export const STATUS_NOTE: Text = {
  en: 'An offer, a hire or a rejection is recorded in the review of the application.',
  fr: 'Une offre, une embauche ou un refus s’enregistre dans l’examen de la candidature.',
};
