import type { Text } from '@/lib/registry';

/** Page copy for each product. Status and features live in /feature-registry.yaml. */
export type ProductCopy = { audience: Text; problem: Text; steps: Text[]; limit: Text };

const t = (en: string, fr: string): Text => ({ en, fr });

export const PRODUCT_COPY: Record<string, ProductCopy> = {
  career: {
    audience: t('People looking for work or planning a change', 'Les personnes en recherche ou en transition'),
    problem: t(
      'Your resume is read by software you never see. If it misreads you, nobody tells you.',
      'Votre CV est lu par des logiciels que vous ne voyez jamais. S’ils se trompent, personne ne vous le dit.',
    ),
    steps: [
      t('You add a resume and agree to let AI read it.', 'Vous ajoutez un CV et acceptez qu’une IA le lise.'),
      t('AIROS lists the claims it found, each with the sentence it came from.', 'AIROS liste les acquis trouvés, chacun avec la phrase d’origine.'),
      t('You confirm, correct or reject each one.', 'Vous confirmez, corrigez ou rejetez chacun d’eux.'),
      t('You can delete the resume and everything taken from it.', 'Vous pouvez supprimer le CV et tout ce qui en a été tiré.'),
    ],
    limit: t(
      'AIROS never writes experience you do not have, and it never applies for a job without you.',
      'AIROS n’invente jamais une expérience et ne postule jamais sans vous.',
    ),
  },
  jobs: {
    audience: t('Job seekers, and employers who want serious applicants', 'Les candidats, et les employeurs qui veulent des candidatures sérieuses'),
    problem: t(
      'Closed jobs stay online for months, and copies of the same job look like new ones.',
      'Des postes pourvus restent en ligne des mois, et les copies d’une même offre semblent nouvelles.',
    ),
    steps: [
      t('A listing arrives from an employer or a source that allows it.', 'Une offre arrive d’un employeur ou d’une source qui l’autorise.'),
      t('Copies of the same job are merged into one.', 'Les copies d’une même offre sont réunies.'),
      t('The page shows the source and the last check.', 'La page indique la source et la dernière vérification.'),
      t('Unknown pay or sponsorship is shown as unknown.', 'Un salaire ou un parrainage inconnu reste affiché comme inconnu.'),
    ],
    limit: t('We do not copy listings from sites that forbid it.', 'Nous ne copions pas les offres des sites qui l’interdisent.'),
  },
  mobility: {
    audience: t('Professionals who want to work in another country', 'Les professionnels qui veulent travailler dans un autre pays'),
    problem: t(
      'People apply abroad for weeks before they learn that they were never eligible.',
      'On postule à l’étranger pendant des semaines avant d’apprendre que l’on n’était pas éligible.',
    ),
    steps: [
      t('You say where you can and want to work.', 'Vous indiquez où vous pouvez et voulez travailler.'),
      t('AIROS links the official page for permits and credentials.', 'AIROS renvoie vers la page officielle sur les permis et diplômes.'),
      t('Anything not confirmed stays marked as unknown.', 'Ce qui n’est pas confirmé reste marqué comme inconnu.'),
    ],
    limit: t('This will be information, not legal advice.', 'Il s’agira d’informations, pas de conseil juridique.'),
  },
  hire: {
    audience: t('Recruiters and hiring managers', 'Les recruteurs et responsables du recrutement'),
    problem: t(
      'Hundreds of polished applications arrive, and nobody agreed what good looks like.',
      'Des centaines de candidatures soignées arrivent, et personne n’a défini ce que l’on cherche.',
    ),
    steps: [
      t('Agree on the criteria before the job opens.', 'Fixez les critères avant d’ouvrir le poste.'),
      t('Review claims next to the evidence for them.', 'Examinez chaque acquis à côté de sa preuve.'),
      t('Invite people to a work sample or an interview.', 'Invitez à une mise en situation ou à un entretien.'),
      t('A named person decides and writes down why.', 'Une personne identifiée décide et note ses raisons.'),
    ],
    limit: t('No model rejects anyone. Missing evidence is shown as missing, not as a weakness.', 'Aucun modèle ne rejette une personne. Une preuve absente est signalée, pas comptée comme une faiblesse.'),
  },
  assess: {
    audience: t('Engineering teams, and the people they test', 'Les équipes techniques et les personnes évaluées'),
    problem: t(
      'Puzzle tests measure practice at puzzles. They say little about the job.',
      'Les tests de type énigme mesurent l’entraînement aux énigmes. Ils disent peu du métier.',
    ),
    steps: [
      t('The team picks a task close to the real work.', 'L’équipe choisit une tâche proche du travail réel.'),
      t('The candidate sees the rules and criteria first.', 'La personne voit d’abord les règles et les critères.'),
      t('Tests run in a sealed environment and give a fixed result.', 'Les tests tournent dans un environnement fermé et donnent un résultat fixe.'),
      t('A reviewer reads the work and signs the conclusion.', 'Un évaluateur lit le travail et signe la conclusion.'),
    ],
    limit: t('No test run means no score. AI may summarise the work; it does not grade it.', 'Sans exécution des tests, pas de score. L’IA peut résumer le travail, pas le noter.'),
  },
  interview: {
    audience: t('Interviewers and candidates', 'Les personnes qui mènent ou passent un entretien'),
    problem: t(
      'Two interviewers ask different questions, then compare impressions.',
      'Deux personnes posent des questions différentes, puis comparent des impressions.',
    ),
    steps: [
      t('Everyone works from the same guide.', 'Tout le monde suit le même guide.'),
      t('Notes are tied to a criterion.', 'Les notes sont liées à un critère.'),
      t('Reviewers write their view before they see the others.', 'Chacun écrit son avis avant de lire celui des autres.'),
      t('The candidate receives a clear answer.', 'La personne reçoit une réponse claire.'),
    ],
    limit: t('We will not score faces, emotions or accents.', 'Nous ne noterons ni les visages, ni les émotions, ni les accents.'),
  },
  passport: {
    audience: t('Professionals, and the organisations that certify them', 'Les professionnels et les organismes qui les certifient'),
    problem: t(
      'You prove the same skills again for every employer, and the proof stays with them.',
      'Vous prouvez les mêmes compétences à chaque employeur, et la preuve reste chez lui.',
    ),
    steps: [
      t('Each claim says how well it is supported.', 'Chaque acquis indique son niveau de preuve.'),
      t('You attach work, results or a certificate.', 'Vous joignez un travail, un résultat ou un certificat.'),
      t('You choose who sees what, and for how long.', 'Vous choisissez qui voit quoi, et combien de temps.'),
      t('You can withdraw access.', 'Vous pouvez retirer l’accès.'),
    ],
    limit: t('There will be no single score for a person.', 'Il n’y aura pas de score unique pour une personne.'),
  },
  learn: {
    audience: t('Professionals, universities and training organisations', 'Les professionnels, universités et organismes de formation'),
    problem: t(
      'A course certificate shows attendance. Employers want to see the skill.',
      'Un certificat montre une présence. Les employeurs veulent voir la compétence.',
    ),
    steps: [
      t('Compare your evidence with a target role.', 'Comparez vos preuves avec un poste visé.'),
      t('Pick what to learn next.', 'Choisissez quoi apprendre ensuite.'),
      t('Finish with a piece of work that shows it.', 'Terminez par un travail qui le démontre.'),
    ],
    limit: t('No plan can promise a job, so ours will not.', 'Aucun plan ne peut promettre un emploi. Le nôtre non plus.'),
  },
  workforce: {
    audience: t('HR and transformation leaders', 'Les responsables RH et transformation'),
    problem: t(
      'Companies hire for skills that someone two floors away already has.',
      'Des entreprises recrutent des compétences que quelqu’un possède déjà deux étages plus bas.',
    ),
    steps: [
      t('Map roles to tasks and skills.', 'Reliez les postes aux tâches et compétences.'),
      t('See gaps for a team, not for a person.', 'Voyez les écarts d’une équipe, pas d’une personne.'),
      t('Change an assumption and see the result.', 'Changez une hypothèse et voyez le résultat.'),
      t('People approve any training or move.', 'Des personnes valident toute formation ou mobilité.'),
    ],
    limit: t('No predictions about who will leave or who should go.', 'Aucune prédiction sur qui partira ou devrait partir.'),
  },
  market: {
    audience: t('Enterprises, universities and public bodies', 'Les entreprises, universités et organismes publics'),
    problem: t(
      'Salary and skills figures travel without a date, a source or a sample size.',
      'Les chiffres sur les salaires et compétences circulent sans date, source ni taille d’échantillon.',
    ),
    steps: [
      t('Collect data we are allowed to use.', 'Collecter des données que nous avons le droit d’utiliser.'),
      t('Show the source and date next to each figure.', 'Afficher la source et la date à côté de chaque chiffre.'),
      t('Say how uncertain it is.', 'Indiquer le degré d’incertitude.'),
    ],
    limit: t('No figure without a source.', 'Aucun chiffre sans source.'),
  },
  trust: {
    audience: t('Candidates, employers and compliance teams', 'Les candidats, employeurs et équipes conformité'),
    problem: t(
      'People rarely know what a hiring system holds about them, or how to fix it.',
      'On sait rarement ce qu’un système de recrutement détient, ni comment le corriger.',
    ),
    steps: [
      t('You are asked before AI reads your document.', 'On vous demande votre accord avant la lecture par l’IA.'),
      t('You see and correct what it found.', 'Vous voyez et corrigez ce qu’elle a trouvé.'),
      t('You can have it deleted, and AIROS says if a copy remains.', 'Vous pouvez le supprimer, et AIROS signale toute copie restante.'),
    ],
    limit: t('We hold no security or privacy certification today.', 'Nous n’avons aujourd’hui aucune certification de sécurité ou de confidentialité.'),
  },
  cloud: {
    audience: t('Developers and partner platforms', 'Les développeurs et plateformes partenaires'),
    problem: t(
      'Hiring data is copied by hand between systems, and breaks on the way.',
      'Les données de recrutement sont recopiées à la main, avec des erreurs.',
    ),
    steps: [
      t('Request access for one purpose.', 'Demandez un accès pour un usage précis.'),
      t('Use a versioned API with clear limits.', 'Utilisez une API versionnée avec des limites claires.'),
      t('Receive signed events.', 'Recevez des événements signés.'),
    ],
    limit: t('No partner will get open access to candidate data.', 'Aucun partenaire n’aura un accès libre aux données des candidats.'),
  },
};
