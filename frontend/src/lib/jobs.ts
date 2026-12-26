import type { Text } from '@/lib/registry';

export const JOB_STATUS: Record<string, Text> = {
  draft: { en: 'Draft', fr: 'Brouillon' },
  open: { en: 'Open', fr: 'Ouvert' },
  paused: { en: 'Paused', fr: 'En pause' },
  closed: { en: 'Closed', fr: 'Fermé' },
};

export const JOB_TYPE: Record<string, Text> = {
  full_time: { en: 'Full time', fr: 'Temps plein' },
  part_time: { en: 'Part time', fr: 'Temps partiel' },
  contract: { en: 'Contract', fr: 'Contrat' },
  internship: { en: 'Internship', fr: 'Stage' },
};

export const REMOTE: Record<string, Text> = {
  onsite: { en: 'On site', fr: 'Sur place' },
  hybrid: { en: 'Hybrid', fr: 'Hybride' },
  remote: { en: 'Remote', fr: 'À distance' },
};
