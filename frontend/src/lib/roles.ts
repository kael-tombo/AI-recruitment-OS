import type { Text } from './registry';

/** The API's roles, as people read them. */
export const ROLE: Record<string, Text> = {
  candidate: { en: 'Candidate', fr: 'Candidat' },
  recruiter: { en: 'Recruiter', fr: 'Recruteur' },
  hiring_manager: { en: 'Hiring manager', fr: 'Responsable du recrutement' },
  interviewer: { en: 'Interviewer', fr: 'Intervieweur' },
  tenant_admin: { en: 'Workspace admin', fr: 'Admin de l’espace' },
  super_admin: { en: 'AIROS operator', fr: 'Opérateur AIROS' },
};
