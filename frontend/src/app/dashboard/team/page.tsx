'use client';

import { useCallback, useEffect, useState } from 'react';
import { ConfirmDialog } from '@/components/ui/confirm-dialog';
import { useToast } from '@/components/ui/toast';
import { errorText, Failure, Field, FIELD, PageTitle, PRIMARY, Rows, SECONDARY } from '@/components/app/ui';
import { useMe } from '@/hooks/use-me';
import { useText } from '@/hooks/use-text';
import type { Text } from '@/lib/registry';
import { ROLE } from '@/lib/roles';
import { api } from '@/services/api/client';
import type { UserTypes } from '@/services/api/types';
import { useLocaleStore } from '@/stores/locale-choice';

type Member = UserTypes.User;

const CAN: Record<string, Text> = {
  recruiter: { en: 'Runs jobs, candidates, interviews and offers. Records decisions.', fr: 'Gère postes, candidats, entretiens et offres. Enregistre les décisions.' },
  hiring_manager: { en: 'Same screens as a recruiter. Records decisions.', fr: 'Mêmes écrans que le recruteur. Enregistre les décisions.' },
  interviewer: { en: 'Adds evidence to a review but does not decide.', fr: 'Ajoute des preuves à une revue mais ne décide pas.' },
  tenant_admin: { en: 'Everything a recruiter does, plus this page and the activity log.', fr: 'Tout ce que fait un recruteur, plus cette page et le journal d’activité.' },
};
const ROLES = Object.keys(CAN);

export default function TeamPage() {
  const text = useText();
  const locale = useLocaleStore((state) => state.locale);
  const me = useMe();
  const { push } = useToast();
  const manages = me?.role === 'tenant_admin' || me?.role === 'super_admin';
  const [members, setMembers] = useState<Member[] | null>(null);
  const [failure, setFailure] = useState('');
  const [adding, setAdding] = useState(false);
  const [busy, setBusy] = useState(false);
  const [handover, setHandover] = useState<{ name: string; email: string; password: string } | null>(null);
  const [asking, setAsking] = useState<{ member: Member; action: 'remove' | 'password' } | null>(null);

  const load = useCallback(() => {
    setFailure('');
    api.users.list().then((list) => setMembers(list.data), (error) => setFailure(errorText(error)));
  }, []);
  useEffect(load, [load]);

  const run = async (action: () => Promise<void>) => {
    setBusy(true);
    try {
      await action();
    } catch (error) {
      push('error', errorText(error));
    } finally {
      setBusy(false);
    }
  };
  const replace = (member: Member) => setMembers((all) => all?.map((m) => (m.id === member.id ? member : m)) ?? null);
  const handOver = (member: UserTypes.UserWithPassword) =>
    setHandover({ name: member.full_name, email: member.email, password: member.temporary_password });

  const add = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const read = (name: string) => String(form.get(name) ?? '').trim();
    void run(async () => {
      handOver(await api.users.create({ full_name: read('full_name'), email: read('email'), role: read('role') }));
      setAdding(false);
      load();
    });
  };

  return (
    <>
      <PageTitle
        lead={text({ en: 'The people who can open this workspace.', fr: 'Les personnes qui ont accès à cet espace.' })}
        actions={
          manages &&
          !adding && (
            <button type="button" onClick={() => setAdding(true)} className={PRIMARY}>
              {text({ en: 'Add a person', fr: 'Ajouter une personne' })}
            </button>
          )
        }
      >
        {text({ en: 'Team', fr: 'Équipe' })}
      </PageTitle>

      {handover && (
        <section role="status" className="mb-8 rounded-lg border border-site-accent p-5">
          <h2 className="text-xl font-semibold">{text({ en: `A password for ${handover.name}`, fr: `Un mot de passe pour ${handover.name}` })}</h2>
          <p className="mt-2 max-w-2xl text-site-muted">
            {text({
              en: 'AIROS sends no email. Give them this password yourself, and ask them to change it in Settings. It is shown only once.',
              fr: 'AIROS n’envoie pas d’e-mail. Transmettez ce mot de passe vous-même, et demandez à la personne de le changer dans Paramètres. Il n’est affiché qu’une fois.',
            })}
          </p>
          <dl className="mt-4 grid gap-x-8 gap-y-2 sm:grid-cols-[auto_1fr]">
            <dt className="text-site-muted">{text({ en: 'Email', fr: 'E-mail' })}</dt>
            <dd className="break-all font-semibold">{handover.email}</dd>
            <dt className="text-site-muted">{text({ en: 'Password', fr: 'Mot de passe' })}</dt>
            <dd data-testid="temporary-password" className="select-all break-all font-mono font-semibold">
              {handover.password}
            </dd>
          </dl>
          <div className="mt-5 flex flex-wrap gap-3">
            <button
              type="button"
              className={SECONDARY}
              onClick={() =>
                void run(async () => {
                  await navigator.clipboard.writeText(handover.password);
                  push('success', text({ en: 'Password copied', fr: 'Mot de passe copié' }));
                })
              }
            >
              {text({ en: 'Copy the password', fr: 'Copier le mot de passe' })}
            </button>
            <button type="button" className={SECONDARY} onClick={() => setHandover(null)}>
              {text({ en: 'I have passed it on', fr: 'Je l’ai transmis' })}
            </button>
          </div>
        </section>
      )}

      {adding && (
        <form onSubmit={add} className="mb-8 max-w-2xl space-y-5 rounded-lg border border-site-line p-5">
          <Field label={text({ en: 'Full name', fr: 'Nom complet' })}>
            <input name="full_name" required maxLength={255} autoFocus autoComplete="off" className={`${FIELD} h-11`} />
          </Field>
          <Field label={text({ en: 'Email', fr: 'E-mail' })}>
            <input name="email" type="email" required autoComplete="off" className={`${FIELD} h-11`} />
          </Field>
          <fieldset>
            <legend className="font-semibold">{text({ en: 'Role', fr: 'Rôle' })}</legend>
            <div className="mt-2 space-y-2">
              {ROLES.map((role) => (
                <label key={role} className="flex gap-3 rounded-md border border-site-line p-3 has-[:checked]:border-site-accent">
                  <input type="radio" name="role" value={role} defaultChecked={role === 'recruiter'} className="mt-1 h-4 w-4 accent-current" />
                  <span>
                    <span className="block font-semibold">{text(ROLE[role])}</span>
                    <span className="block text-[0.95rem] text-site-muted">{text(CAN[role])}</span>
                  </span>
                </label>
              ))}
            </div>
          </fieldset>
          <div className="flex flex-wrap gap-3">
            <button type="submit" disabled={busy} className={PRIMARY}>
              {text({ en: 'Create the account', fr: 'Créer le compte' })}
            </button>
            <button type="button" onClick={() => setAdding(false)} className={SECONDARY}>
              {text({ en: 'Cancel', fr: 'Annuler' })}
            </button>
          </div>
        </form>
      )}

      {failure && <Failure message={failure} onRetry={load} />}
      {!members && !failure && <Rows />}
      {members && (
        <ul className="border-t border-site-line">
          {members.map((member) => {
            const fixed = !manages || member.id === me?.id || member.role === 'super_admin';
            const off = member.status !== 'active';
            return (
              <li key={member.id} className="grid items-center gap-x-6 gap-y-3 border-b border-site-line py-4 lg:grid-cols-[minmax(0,1fr)_14rem_22rem]">
                <div className="min-w-0">
                  <p className="break-words font-semibold">
                    {member.full_name}
                    {member.id === me?.id && <span className="font-normal text-site-muted"> {text({ en: '(you)', fr: '(vous)' })}</span>}
                  </p>
                  <p className="truncate text-[0.95rem] text-site-muted">{member.email}</p>
                  <p className="text-[0.95rem] text-site-muted">
                    {member.status === 'suspended' && text({ en: 'Access removed', fr: 'Accès retiré' })}
                    {member.status === 'inactive' && text({ en: 'Closed their account', fr: 'A fermé son compte' })}
                    {!off &&
                      (member.last_login_at
                        ? `${text({ en: 'Last signed in', fr: 'Dernière connexion' })} ${new Date(member.last_login_at).toLocaleDateString(locale, { dateStyle: 'medium' })}`
                        : text({ en: 'Has never signed in', fr: 'Ne s’est jamais connecté' }))}
                  </p>
                </div>
                {fixed ? (
                  <p>{ROLE[member.role] ? text(ROLE[member.role]) : member.role}</p>
                ) : (
                  <select
                    aria-label={text({ en: `Role of ${member.full_name}`, fr: `Rôle de ${member.full_name}` })}
                    value={member.role}
                    disabled={busy || off}
                    onChange={(event) => {
                      const role = event.target.value;
                      void run(async () => {
                        replace(await api.users.update(member.id, { role }));
                        push('success', text({ en: 'Role changed. It applies within 30 minutes.', fr: 'Rôle modifié. Il s’applique d’ici 30 minutes.' }));
                      });
                    }}
                    className={`${FIELD} h-11 py-0`}
                  >
                    {ROLES.map((role) => (
                      <option key={role} value={role}>
                        {text(ROLE[role])}
                      </option>
                    ))}
                  </select>
                )}
                {!fixed && (
                  <div className="flex flex-wrap gap-2 lg:justify-end">
                    {member.status === 'active' && (
                      <>
                        <button type="button" disabled={busy} className={SECONDARY} onClick={() => setAsking({ member, action: 'password' })}>
                          {text({ en: 'New password', fr: 'Nouveau mot de passe' })}
                        </button>
                        <button type="button" disabled={busy} className={SECONDARY} onClick={() => setAsking({ member, action: 'remove' })}>
                          {text({ en: 'Remove access', fr: 'Retirer l’accès' })}
                        </button>
                      </>
                    )}
                    {member.status === 'suspended' && (
                      <button
                        type="button"
                        disabled={busy}
                        className={SECONDARY}
                        onClick={() => void run(async () => replace(await api.users.update(member.id, { status: 'active' })))}
                      >
                        {text({ en: 'Give access back', fr: 'Rendre l’accès' })}
                      </button>
                    )}
                  </div>
                )}
              </li>
            );
          })}
        </ul>
      )}

      {asking && (
        <ConfirmDialog
          isOpen
          onClose={() => setAsking(null)}
          loading={busy}
          destructive={asking.action === 'remove'}
          title={
            asking.action === 'remove'
              ? text({ en: `Remove access for ${asking.member.full_name}?`, fr: `Retirer l’accès de ${asking.member.full_name} ?` })
              : text({ en: `Make a new password for ${asking.member.full_name}?`, fr: `Créer un nouveau mot de passe pour ${asking.member.full_name} ?` })
          }
          description={
            asking.action === 'remove'
              ? text({
                  en: 'They can no longer sign in. A page they have open stops working within 30 minutes. Their notes and decisions stay. You can give access back later.',
                  fr: 'Cette personne ne pourra plus se connecter. Une page déjà ouverte cesse de fonctionner d’ici 30 minutes. Ses notes et décisions restent. Vous pourrez rendre l’accès plus tard.',
                })
              : text({
                  en: 'Their current password stops working at once, and they are signed out everywhere within 30 minutes.',
                  fr: 'Le mot de passe actuel cesse de fonctionner aussitôt, et la personne est déconnectée partout d’ici 30 minutes.',
                })
          }
          confirmLabel={asking.action === 'remove' ? text({ en: 'Remove', fr: 'Retirer' }) : text({ en: 'Make a new password', fr: 'Créer le mot de passe' })}
          cancelLabel={text({ en: 'Cancel', fr: 'Annuler' })}
          onConfirm={() =>
            run(async () => {
              if (asking.action === 'remove') replace(await api.users.delete(asking.member.id));
              else handOver(await api.users.resetPassword(asking.member.id));
              setAsking(null);
            })
          }
        />
      )}
    </>
  );
}
