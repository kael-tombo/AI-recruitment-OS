import type { Text } from '@/lib/registry';

const t = (en: string, fr: string): Text => ({ en, fr });

export type Solution = { slug: string; name: Text; title: Text; lead: Text; needs: { need: Text; answer: Text; product: string }[]; cta: { label: Text; href: string } };

const PILOT = { label: t('Ask for a pilot', 'Demander un pilote'), href: '/contact?intent=pilot' };

export const SOLUTIONS: Solution[] = [
  {
    slug: 'professionals',
    name: t('For professionals', 'Pour les professionnels'),
    title: t('Be judged on what you can do.', 'Soyez jugé sur ce que vous savez faire.'),
    lead: t(
      'Keep your professional record in one private place, check what software says about you, and decide who sees it.',
      'Gardez votre parcours dans un espace privé, vérifiez ce que les logiciels disent de vous et décidez qui le voit.',
    ),
    needs: [
      { need: t('See how AI reads your resume', 'Voir comment l’IA lit votre CV'), answer: t('Every claim comes with the sentence it was taken from.', 'Chaque acquis est affiché avec sa phrase d’origine.'), product: 'career' },
      { need: t('Find jobs that still exist', 'Trouver des offres encore ouvertes'), answer: t('Listings with a source and a last check.', 'Des offres avec source et dernière vérification.'), product: 'jobs' },
      { need: t('Prove a skill once', 'Prouver une compétence une seule fois'), answer: t('Evidence you own and can share again.', 'Des preuves qui vous appartiennent et se partagent à nouveau.'), product: 'passport' },
      { need: t('Plan your next role', 'Préparer votre prochain poste'), answer: t('Compare your evidence with what the role asks for.', 'Comparez vos preuves avec ce que demande le poste.'), product: 'learn' },
    ],
    cta: { label: t('Create a private account', 'Créer un compte privé'), href: '/register' },
  },
  {
    slug: 'employers',
    name: t('For employers', 'Pour les employeurs'),
    title: t('Read evidence, not adjectives.', 'Lisez des preuves, pas des adjectifs.'),
    lead: t(
      'For recruiters, hiring managers and agencies who need to compare people fairly and explain the result.',
      'Pour les recruteurs, responsables et cabinets qui doivent comparer équitablement et expliquer leur choix.',
    ),
    needs: [
      { need: t('Handle volume without keyword filters', 'Gérer le volume sans filtres par mots-clés'), answer: t('Structured claims with a source, reviewed by a person.', 'Des acquis structurés et sourcés, examinés par une personne.'), product: 'hire' },
      { need: t('Test the work itself', 'Tester le travail lui-même'), answer: t('Realistic tasks with fixed tests and agreed criteria.', 'Des tâches réalistes, des tests fixes et des critères convenus.'), product: 'assess' },
      { need: t('Make interviews comparable', 'Rendre les entretiens comparables'), answer: t('One guide and one set of criteria per role.', 'Un guide et une grille par poste.'), product: 'interview' },
      { need: t('Explain a decision later', 'Expliquer une décision plus tard'), answer: t('Who decided, when, and on what evidence.', 'Qui a décidé, quand, et sur quelles preuves.'), product: 'trust' },
    ],
    cta: PILOT,
  },
  {
    slug: 'enterprises',
    name: t('For enterprises', 'Pour les grandes entreprises'),
    title: t('Find the skills you already have.', 'Trouvez les compétences que vous avez déjà.'),
    lead: t(
      'For organisations that want to move people into new work before they look outside.',
      'Pour les organisations qui veulent faire évoluer leurs équipes avant de chercher ailleurs.',
    ),
    needs: [
      { need: t('Understand team skills', 'Comprendre les compétences des équipes'), answer: t('Gaps shown for groups, never as a ranking of people.', 'Des écarts par groupe, jamais un classement de personnes.'), product: 'workforce' },
      { need: t('Plan work between people and AI', 'Répartir le travail entre humains et IA'), answer: t('Scenarios built on assumptions you can read and change.', 'Des scénarios dont les hypothèses se lisent et se modifient.'), product: 'workforce' },
      { need: t('Train for real gaps', 'Former sur de vrais écarts'), answer: t('Learning that ends with evidence.', 'Un apprentissage qui se termine par une preuve.'), product: 'learn' },
      { need: t('Connect your systems', 'Connecter vos systèmes'), answer: t('Scoped access and signed events.', 'Un accès restreint et des événements signés.'), product: 'cloud' },
    ],
    cta: PILOT,
  },
  {
    slug: 'institutions',
    name: t('For institutions', 'Pour les établissements'),
    title: t('Connect a course to a first job.', 'Reliez une formation à un premier emploi.'),
    lead: t(
      'For universities and training organisations that want graduates to leave with proof, not only a diploma.',
      'Pour les universités et organismes qui veulent des diplômés munis de preuves, pas seulement d’un diplôme.',
    ),
    needs: [
      { need: t('Assess practical ability', 'Évaluer la pratique'), answer: t('Tasks close to the job, with open criteria.', 'Des tâches proches du métier, avec des critères ouverts.'), product: 'assess' },
      { need: t('Give graduates portable proof', 'Donner des preuves transportables'), answer: t('Credentials they keep and control.', 'Des attestations qu’ils gardent et contrôlent.'), product: 'passport' },
      { need: t('Follow what employers need', 'Suivre les besoins des employeurs'), answer: t('Signals with a source and a date.', 'Des signaux avec source et date.'), product: 'market' },
    ],
    cta: PILOT,
  },
];
