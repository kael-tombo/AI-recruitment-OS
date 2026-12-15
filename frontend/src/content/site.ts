import type { Text } from '@/lib/registry';

const t = (en: string, fr: string): Text => ({ en, fr });

/** Employment problems and our answer. All are hypotheses: docs/product/PAIN_POINT_REGISTRY.md */
export const PROBLEMS: { problem: Text; answer: Text; product: string }[] = [
  { problem: t('AI writes applications faster than anyone can read them', 'L’IA écrit des candidatures plus vite qu’on ne peut les lire'), answer: t('Show the evidence behind each claim', 'Montrer la preuve derrière chaque acquis'), product: 'career' },
  { problem: t('Recruiters filter by keyword to survive the volume', 'Les recruteurs filtrent par mots-clés pour tenir le volume'), answer: t('Structured evidence and a person who reviews it', 'Des preuves structurées et une personne qui les examine'), product: 'hire' },
  { problem: t('Jobs that are closed, copied or never existed', 'Des offres pourvues, copiées ou fictives'), answer: t('A source and a last check on every listing', 'Une source et une vérification pour chaque offre'), product: 'jobs' },
  { problem: t('Tests that do not look like the work', 'Des tests qui ne ressemblent pas au travail'), answer: t('Realistic tasks, fixed tests, human review', 'Des tâches réalistes, des tests fixes, une revue humaine'), product: 'assess' },
  { problem: t('Silence after you apply', 'Le silence après une candidature'), answer: t('A status for everyone, including a no', 'Un statut pour chacun, y compris un refus'), product: 'interview' },
  { problem: t('Tasks change faster than job titles', 'Les tâches changent plus vite que les intitulés'), answer: t('Plan by skill and task, not by title', 'Planifier par compétence et tâche, pas par intitulé'), product: 'workforce' },
];

export const DECISIONS: { actor: Text; does: Text; never: Text }[] = [
  { actor: t('AI suggests', 'L’IA propose'), does: t('Finds claims in a document and drafts text. Its output is labelled.', 'Elle trouve des acquis et rédige des brouillons. Ses résultats sont signalés.'), never: t('Never gives a verdict on a person.', 'Elle ne rend jamais de verdict sur une personne.') },
  { actor: t('Tests measure', 'Les tests mesurent'), does: t('Run the same way for everyone and can be repeated.', 'Ils s’exécutent de la même façon pour tous et se répètent.'), never: t('Never show a result that was not run.', 'Ils n’affichent jamais un résultat non exécuté.') },
  { actor: t('People decide', 'Les personnes décident'), does: t('Read the evidence, make the decision and sign the reason.', 'Elles lisent les preuves, décident et signent leurs raisons.'), never: t('Never hidden behind a score.', 'Elles ne se cachent jamais derrière un score.') },
];

/** Trust page. Each item says what is true today, checked against the code. */
export const TRUST: { title: Text; now: Text; open?: Text }[] = [
  { title: t('AI and your data', 'L’IA et vos données'), now: t('AI reads a resume only after you agree. Email addresses, phone numbers and links are removed first.', 'L’IA lit un CV seulement après votre accord. Adresses e-mail, numéros et liens sont d’abord retirés.'), open: t('Our shared AI platform cannot delete a single task yet. For that reason, production refuses to send it personal data.', 'Notre plateforme d’IA partagée ne peut pas encore supprimer une tâche isolée. La production refuse donc de lui envoyer des données personnelles.') },
  { title: t('Human oversight', 'Contrôle humain'), now: t('No model rejects or selects a person. You review every claim that AI takes from your resume.', 'Aucun modèle ne rejette ni ne choisit une personne. Vous vérifiez chaque acquis tiré de votre CV.'), open: t('The signed decision record for employers is not built yet.', 'La trace signée des décisions côté employeur n’est pas encore construite.') },
  { title: t('Where a claim comes from', 'L’origine d’un acquis'), now: t('Each claim shows its sentence in your document. A claim without one is marked as unsupported.', 'Chaque acquis montre sa phrase d’origine. Sans phrase, il est marqué comme non étayé.') },
  { title: t('Who can see what', 'Qui voit quoi'), now: t('Each person who signs up gets a separate private workspace. Employers cannot open candidate resumes or claims.', 'Chaque inscription crée un espace privé séparé. Les employeurs ne peuvent ouvrir ni les CV ni les acquis.'), open: t('Sharing with an employer is not built yet.', 'Le partage avec un employeur n’est pas encore construit.') },
  { title: t('Retention and deletion', 'Conservation et suppression'), now: t('Deleting a resume removes the file record, the text and every claim from AIROS. If a copy may remain elsewhere, AIROS tells you.', 'Supprimer un CV efface d’AIROS le document, le texte et chaque acquis. Si une copie peut subsister ailleurs, AIROS vous le dit.'), open: t('We have not tested restoring and expiring backups.', 'Nous n’avons pas testé la restauration ni l’expiration des sauvegardes.') },
  { title: t('Assessment fairness', 'Équité des évaluations'), now: t('Candidate code is not run and no score is shown until we have a sealed environment for it.', 'Le code des candidats n’est pas exécuté et aucun score n’est affiché sans environnement isolé.'), open: t('Our criteria have not been validated with employers.', 'Nos critères n’ont pas été validés avec des employeurs.') },
  { title: t('Security', 'Sécurité'), now: t('The API refuses any request without a signed-in user, apart from a short reviewed list.', 'L’API refuse toute requête sans utilisateur connecté, sauf une courte liste vérifiée.'), open: t('No outside penetration test has been done. We hold no certification such as SOC 2 or ISO 27001.', 'Aucun test d’intrusion externe n’a été réalisé. Nous n’avons aucune certification de type SOC 2 ou ISO 27001.') },
  { title: t('Accessibility', 'Accessibilité'), now: t('We aim for WCAG 2.2 AA.', 'Nous visons le niveau AA des WCAG 2.2.'), open: t('No full audit has been done, so we do not claim conformance. Tell us what blocks you.', 'Aucun audit complet n’a été fait : nous ne revendiquons pas la conformité. Dites-nous ce qui vous bloque.') },
];
