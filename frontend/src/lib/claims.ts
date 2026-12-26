import type { Text } from './registry';
import type { ResumeTypes, ShareTypes } from '@/services/api/types';

export const CLAIM_KIND: Record<ResumeTypes.Claim['kind'], Text> = {
  experience: { en: 'Experience', fr: 'Expérience' },
  skill: { en: 'Skills', fr: 'Compétences' },
  project: { en: 'Projects', fr: 'Projets' },
  education: { en: 'Education', fr: 'Formation' },
  credential: { en: 'Credentials', fr: 'Diplômes et certificats' },
  language: { en: 'Languages', fr: 'Langues' },
};
export const CLAIM_KINDS = Object.keys(CLAIM_KIND) as ResumeTypes.Claim['kind'][];

/** None of these means "verified". AIROS does not check a claim with anyone. */
export const CLAIM_EVIDENCE: Record<ShareTypes.Evidence, Text> = {
  resume_states_it: { en: 'Written in the resume', fr: 'Écrit dans le CV' },
  resume_suggests_it: { en: 'Suggested by the resume', fr: 'Suggéré par le CV' },
  own_statement: { en: 'Their own statement', fr: 'Déclaré par la personne' },
};
