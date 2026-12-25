'use client';

import { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { useToast } from '@/components/ui/toast';
import { errorText, Failure, LINK, PageTitle, Rows, SECONDARY } from '@/components/app/ui';
import { useMe } from '@/hooks/use-me';
import { useText } from '@/hooks/use-text';
import type { Text } from '@/lib/registry';
import { api, type ContactMessage } from '@/services/api/client';
import type { ComplianceTypes } from '@/services/api/types';
import { useLocaleStore } from '@/stores/locale-choice';

const PAGE = 25;

/** Actions without a sentence here are shown by their code, never hidden. */
const ACTION: Record<string, Text> = {
  'user.login': { en: 'Signed in', fr: 'Connexion' },
  'user.register': { en: 'Created an account', fr: 'Création d’un compte' },
  'user.member_added': { en: 'Added a person to the team', fr: 'Ajout d’une personne à l’équipe' },
  'user.renamed': { en: 'Changed a person’s name', fr: 'Changement du nom d’une personne' },
  'user.role_changed': { en: 'Changed a person’s role', fr: 'Changement du rôle d’une personne' },
  'user.suspended': { en: 'Removed a person’s access', fr: 'Retrait de l’accès d’une personne' },
  'user.restored': { en: 'Gave a person’s access back', fr: 'Accès rendu à une personne' },
  'user.password_reset': { en: 'Made a new password for a person', fr: 'Nouveau mot de passe pour une personne' },
  'user.password_changed': { en: 'Changed their password', fr: 'Changement de son mot de passe' },
  'user.profile_updated': { en: 'Changed their profile', fr: 'Modification de son profil' },
  'tenant.plan_changed': { en: 'Changed the plan of a workspace', fr: 'Changement de l’offre d’un espace' },
  'tenant.suspended': { en: 'Suspended a workspace', fr: 'Suspension d’un espace' },
  'tenant.restored': { en: 'Gave a workspace its access back', fr: 'Accès rendu à un espace' },
  '2fa.enable': { en: 'Turned on sign-in codes', fr: 'Activation des codes de connexion' },
  '2fa.disable': { en: 'Turned off sign-in codes', fr: 'Désactivation des codes de connexion' },
  'gdpr.export': { en: 'Exported a person’s data', fr: 'Export des données d’une personne' },
  'gdpr.delete': { en: 'Erased a person’s data', fr: 'Effacement des données d’une personne' },
};

function When({ at }: { at: string }) {
  const locale = useLocaleStore((state) => state.locale);
  return (
    <time dateTime={at} className="text-[0.95rem] text-site-muted">
      {new Date(at).toLocaleString(locale, { dateStyle: 'medium', timeStyle: 'short' })}
    </time>
  );
}

function ActivityLog() {
  const text = useText();
  const [entries, setEntries] = useState<ComplianceTypes.AuditEntry[] | null>(null);
  const [more, setMore] = useState(false);
  const [failure, setFailure] = useState('');

  const load = useCallback((offset: number) => {
    setFailure('');
    api.compliance.getAuditLog({ limit: String(PAGE), offset: String(offset) }).then(
      ({ data }) => {
        setEntries((shown) => (offset && shown ? [...shown, ...data.filter((entry) => !shown.some((s) => s.id === entry.id))] : data));
        setMore(data.length === PAGE);
      },
      (error) => setFailure(errorText(error)),
    );
  }, []);
  useEffect(() => load(0), [load]);

  return (
    <section>
      <h2 className="text-2xl font-semibold">{text({ en: 'Activity log', fr: 'Journal d’activité' })}</h2>
      <p className="mb-5 mt-1 text-site-muted">
        {text({
          en: 'Sign-ins, team changes and data requests in this workspace, newest first.',
          fr: 'Connexions, changements d’équipe et demandes sur les données dans cet espace, du plus récent au plus ancien.',
        })}
      </p>
      {!entries && !failure && <Rows />}
      {entries?.length === 0 && <p>{text({ en: 'Nothing recorded yet.', fr: 'Rien d’enregistré pour l’instant.' })}</p>}
      {entries && entries.length > 0 && (
        <ul className="border-t border-site-line">
          {entries.map((entry) => (
            <li key={entry.id} className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1 border-b border-site-line py-3">
              <div className="min-w-0">
                <p className="font-semibold">
                  {ACTION[entry.action] ? text(ACTION[entry.action]) : <code className="break-all text-[0.95rem]">{entry.action}</code>}
                  {entry.outcome !== 'success' && <span className="font-normal"> {text({ en: '(refused)', fr: '(refusé)' })}</span>}
                </p>
                <p className="break-all text-[0.95rem] text-site-muted">{entry.actor_email ?? 'AIROS'}</p>
              </div>
              <When at={entry.created_at} />
            </li>
          ))}
        </ul>
      )}
      {failure && <Failure message={failure} onRetry={() => load(entries?.length ?? 0)} />}
      {more && !failure && (
        <button type="button" onClick={() => load(entries?.length ?? 0)} className={`${SECONDARY} mt-5`}>
          {text({ en: 'Show older entries', fr: 'Voir les plus anciennes' })}
        </button>
      )}
    </section>
  );
}

/** What visitors wrote on the public contact page. The API gives it to an AIROS operator only. */
function Messages() {
  const text = useText();
  const { push } = useToast();
  const [messages, setMessages] = useState<ContactMessage[] | null>(null);
  const [failure, setFailure] = useState('');

  const load = useCallback(() => {
    setFailure('');
    api.contact.list().then(setMessages, (error) => setFailure(errorText(error)));
  }, []);
  useEffect(load, [load]);

  const erase = async (message: ContactMessage) => {
    if (!window.confirm(text({ en: `Erase the message from ${message.name} for good?`, fr: `Effacer définitivement le message de ${message.name} ?` }))) return;
    try {
      await api.contact.erase(message.id);
      setMessages((all) => all?.filter((m) => m.id !== message.id) ?? null);
    } catch (error) {
      push('error', errorText(error));
    }
  };

  return (
    <section>
      <h2 className="mb-5 text-2xl font-semibold">{text({ en: 'Messages from the website', fr: 'Messages du site' })}</h2>
      {failure && <Failure message={failure} onRetry={load} />}
      {!messages && !failure && <Rows count={3} />}
      {messages?.length === 0 && <p>{text({ en: 'No message yet.', fr: 'Aucun message pour l’instant.' })}</p>}
      {messages && messages.length > 0 && (
        <ul className="border-t border-site-line">
          {messages.map((message) => (
            <li key={message.id} className="border-b border-site-line py-4">
              <div className="flex flex-wrap items-baseline justify-between gap-x-6">
                <p className="break-words font-semibold">
                  {message.name}
                  {message.organization && `, ${message.organization}`}
                </p>
                <When at={message.created_at} />
              </div>
              <a href={`mailto:${message.email}`} className={`${LINK} break-all`}>
                {message.email}
              </a>
              <p className="mt-2 max-w-3xl whitespace-pre-wrap break-words">{message.message}</p>
              <button type="button" onClick={() => void erase(message)} className={`${SECONDARY} mt-3`}>
                {text({ en: 'Erase', fr: 'Effacer' })}
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

export default function AdminPage() {
  const text = useText();
  const me = useMe();
  const admin = me?.role === 'tenant_admin' || me?.role === 'super_admin';
  return (
    <>
      <PageTitle>{text({ en: 'Administration', fr: 'Administration' })}</PageTitle>
      {!me && <Rows />}
      {me && !admin && <p>{text({ en: 'Only a workspace admin can open this page.', fr: 'Seul un admin de l’espace peut ouvrir cette page.' })}</p>}
      {admin && (
        <div className="space-y-12">
          <ul className="space-y-3">
            {me.role === 'tenant_admin' && (
              <li>
                <Link href="/dashboard/team" className={LINK}>
                  {text({ en: 'Team', fr: 'Équipe' })}
                </Link>
                <p className="text-site-muted">{text({ en: 'Add people, change roles, remove access.', fr: 'Ajouter des personnes, changer les rôles, retirer des accès.' })}</p>
              </li>
            )}
            <li>
              <Link href="/dashboard/admin/compliance" className={LINK}>
                {text({ en: 'Data and compliance', fr: 'Données et conformité' })}
              </Link>
              <p className="text-site-muted">{text({ en: 'What AIROS protects today, and what is missing.', fr: 'Ce qu’AIROS protège aujourd’hui, et ce qui manque.' })}</p>
            </li>
          </ul>
          {me.role === 'super_admin' && <Messages />}
          <ActivityLog />
        </div>
      )}
    </>
  );
}
