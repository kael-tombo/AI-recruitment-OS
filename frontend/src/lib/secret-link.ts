import type { Text } from '@/lib/registry';

/** Pages that a candidate opens with a code and no account. */

/** The part after # never reaches a server as part of the address. */
export const codeInAddress = () => window.location.hash.slice(1);

export const NO_CODE: Text = {
  en: 'This page needs the full link that the employer sent you. Part of it may be missing.',
  fr: 'Cette page a besoin du lien complet envoyé par l’employeur. Il en manque peut-être une partie.',
};
const NOTHING: Text = {
  en: 'This link does not open anything. It may have expired. Ask the employer for a new one.',
  fr: 'Ce lien n’ouvre rien. Il a peut-être expiré. Demandez-en un nouveau à l’employeur.',
};
const TOO_MANY: Text = { en: 'Too many tries. Wait a minute and try again.', fr: 'Trop d’essais. Patientez une minute puis réessayez.' };
const OTHER: Text = { en: 'This did not work. Try again in a moment.', fr: 'Cela n’a pas fonctionné. Réessayez dans un instant.' };

export const explain = (error: unknown): Text => {
  const status = (error as { status?: number })?.status;
  return status === 404 ? NOTHING : status === 429 ? TOO_MANY : OTHER;
};
