'use client';

import Link from 'next/link';
import { LINK, PageTitle, PRIMARY } from '@/components/app/ui';
import { useMe } from '@/hooks/use-me';
import { useText } from '@/hooks/use-text';
import { isCandidate, type Text } from '@/lib/registry';

type Topic = { title: Text; body: Text; link?: { href: string; label: Text } };

const FOR_STAFF: Topic[] = [
  {
    title: { en: 'Start a job', fr: 'Commencer un poste' },
    body: {
      en: 'Create the job and list what the person must be able to do. It stays a draft until you change its status to Open.',
      fr: 'Créez le poste et listez ce que la personne doit savoir faire. Il reste en brouillon jusqu’à ce que vous choisissiez le statut Ouvert.',
    },
    link: { href: '/dashboard/jobs/new', label: { en: 'Create a job', fr: 'Créer un poste' } },
  },
  {
    title: { en: 'Review a person', fr: 'Évaluer une personne' },
    body: {
      en: 'Open an application from the pipeline. Under each criterion, write what you saw and where. Everyone on the review sees who wrote it. Only the author can remove it.',
      fr: 'Ouvrez une candidature depuis le processus. Sous chaque critère, écrivez ce que vous avez vu et où. Chacun voit qui l’a écrit. Seul l’auteur peut le retirer.',
    },
    link: { href: '/dashboard/pipeline', label: { en: 'Open the pipeline', fr: 'Ouvrir le processus' } },
  },
  {
    title: { en: 'Make an offer, hire or reject', fr: 'Proposer, embaucher ou refuser' },
    body: {
      en: 'These need a decision with a reason of at least 20 characters. AIROS stores your name, the reason and the evidence as it stood. Nobody can edit it. Interviewers add evidence but do not decide.',
      fr: 'Ces étapes demandent une décision et une raison d’au moins 20 caractères. AIROS garde votre nom, la raison et les preuves du moment. Personne ne peut la modifier. Les intervieweurs ajoutent des preuves mais ne décident pas.',
    },
  },
  {
    title: { en: 'Change your mind', fr: 'Changer d’avis' },
    body: {
      en: 'Record a new decision on the same application. The earlier one stays in the history.',
      fr: 'Enregistrez une nouvelle décision sur la même candidature. La précédente reste dans l’historique.',
    },
  },
];

const FOR_CANDIDATES: Topic[] = [
  {
    title: { en: 'Check your resume', fr: 'Vérifier votre CV' },
    body: {
      en: 'Add a file, then go through each claim next to the sentence it came from. Confirm it, correct it or reject it.',
      fr: 'Ajoutez un fichier, puis passez chaque acquis en revue à côté de la phrase dont il vient. Confirmez, corrigez ou rejetez.',
    },
    link: { href: '/dashboard/my-resume', label: { en: 'Open my resume', fr: 'Ouvrir mon CV' } },
  },
  {
    title: { en: 'Delete your data', fr: 'Supprimer vos données' },
    body: {
      en: 'Deleting a resume removes its text and every claim. If a copy may remain elsewhere, AIROS tells you.',
      fr: 'Supprimer un CV efface son texte et chaque acquis. Si une copie peut subsister ailleurs, AIROS vous le dit.',
    },
  },
];

export default function HelpPage() {
  const text = useText();
  const me = useMe();
  if (!me) return null;
  return (
    <>
      <PageTitle
        actions={
          <Link href="/contact" className={PRIMARY}>
            {text({ en: 'Write to us', fr: 'Nous écrire' })}
          </Link>
        }
      >
        {text({ en: 'Help', fr: 'Aide' })}
      </PageTitle>
      <div className="max-w-4xl border-t border-site-line">
        {(isCandidate(me.role) ? FOR_CANDIDATES : FOR_STAFF).map((topic) => (
          <section key={topic.title.en} className="grid gap-x-10 gap-y-2 border-b border-site-line py-6 md:grid-cols-[15rem_minmax(0,1fr)]">
            <h2 className="text-lg font-semibold">{text(topic.title)}</h2>
            <div>
              <p className="leading-relaxed">{text(topic.body)}</p>
              {topic.link && (
                <Link href={topic.link.href} className={`mt-2 inline-flex min-h-9 items-center ${LINK}`}>
                  {text(topic.link.label)}
                </Link>
              )}
            </div>
          </section>
        ))}
      </div>
    </>
  );
}
