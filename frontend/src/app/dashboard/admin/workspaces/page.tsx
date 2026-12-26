'use client';

import { useCallback, useEffect, useState } from 'react';
import { ConfirmDialog } from '@/components/ui/confirm-dialog';
import { useToast } from '@/components/ui/toast';
import { errorText, Failure, Field, FIELD, PageTitle, Rows, SECONDARY } from '@/components/app/ui';
import { useMe } from '@/hooks/use-me';
import { useText } from '@/hooks/use-text';
import { api } from '@/services/api/client';
import type { BillingTypes, TenantTypes } from '@/services/api/types';

type Workspace = TenantTypes.Workspace;
type Plan = BillingTypes.Plan;

/** The seat limit, or null when the plan has none in practice (enterprise stores 9999). */
const limit = (plan: Plan | undefined, resource: string) => {
  const value = plan?.limits[resource];
  return value === undefined || value < 0 || value >= 9999 ? null : value;
};

function Workspaces() {
  const text = useText();
  const { push } = useToast();
  const [workspaces, setWorkspaces] = useState<Workspace[] | null>(null);
  const [plans, setPlans] = useState<Plan[]>([]);
  const [failure, setFailure] = useState('');
  const [search, setSearch] = useState('');
  const [busy, setBusy] = useState(false);
  const [suspending, setSuspending] = useState<Workspace | null>(null);

  const load = useCallback(() => {
    setFailure('');
    Promise.all([api.tenants.list(), api.billing.listPlans()]).then(
      ([list, offered]) => {
        setPlans(offered.data);
        setWorkspaces(list.data);
      },
      (error) => setFailure(errorText(error)),
    );
  }, []);
  useEffect(load, [load]);

  const change = async (workspace: Workspace, data: { plan?: string; status?: string }, done: string) => {
    setBusy(true);
    try {
      await api.tenants.update(workspace.id, data);
      setWorkspaces((all) => all?.map((w) => (w.id === workspace.id ? { ...w, ...data } : w)) ?? null);
      push('success', done);
    } catch (error) {
      push('error', errorText(error));
    } finally {
      setBusy(false);
      setSuspending(null);
    }
  };

  const wanted = search.trim().toLowerCase();
  const shown = workspaces?.filter((w) => [w.name, w.id, w.admin_email ?? ''].some((value) => value.toLowerCase().includes(wanted)));

  return (
    <>
      {failure && <Failure message={failure} onRetry={load} />}
      {!workspaces && !failure && <Rows />}
      {workspaces && workspaces.length > 0 && (
        <div className="mb-6 max-w-md">
          <Field label={text({ en: 'Find a workspace', fr: 'Trouver un espace' })} hint={text({ en: 'By name, identifier or admin email.', fr: 'Par nom, identifiant ou e-mail de l’admin.' })}>
            <input type="search" value={search} onChange={(event) => setSearch(event.target.value)} className={`${FIELD} h-11`} />
          </Field>
        </div>
      )}
      {workspaces?.length === 0 && <p>{text({ en: 'No workspace yet.', fr: 'Aucun espace pour l’instant.' })}</p>}
      {workspaces && workspaces.length > 0 && shown?.length === 0 && <p>{text({ en: 'No workspace matches.', fr: 'Aucun espace ne correspond.' })}</p>}
      {shown && shown.length > 0 && (
        <ul className="border-t border-site-line">
          {shown.map((workspace) => {
            const seats = limit(plans.find((plan) => plan.id === workspace.plan), 'users');
            return (
              <li key={workspace.id} className="grid items-center gap-x-6 gap-y-3 border-b border-site-line py-4 lg:grid-cols-[minmax(0,1fr)_14rem_12rem]">
                <div className="min-w-0">
                  <p className="break-words font-semibold">{workspace.name}</p>
                  <p className="break-all text-[0.95rem] text-site-muted">{workspace.admin_email ?? text({ en: 'No admin account', fr: 'Aucun compte admin' })}</p>
                  <p className="text-[0.95rem] text-site-muted">
                    {seats === null
                      ? text({ en: `Members: ${workspace.members}`, fr: `Membres : ${workspace.members}` })
                      : text({ en: `Members: ${workspace.members} of ${seats}`, fr: `Membres : ${workspace.members} sur ${seats}` })}
                  </p>
                  {workspace.status !== 'active' && <p className="font-semibold">{text({ en: 'Suspended', fr: 'Suspendu' })}</p>}
                </div>
                <select
                  aria-label={text({ en: `Plan of ${workspace.name}`, fr: `Offre de ${workspace.name}` })}
                  value={workspace.plan}
                  disabled={busy}
                  onChange={(event) =>
                    void change(workspace, { plan: event.target.value }, text({ en: 'Plan changed. The new limits apply now.', fr: 'Offre modifiée. Les nouvelles limites s’appliquent.' }))
                  }
                  className={`${FIELD} h-11 py-0`}
                >
                  {plans.map((plan) => (
                    <option key={plan.id} value={plan.id}>
                      {plan.name}
                    </option>
                  ))}
                </select>
                <div className="lg:text-right">
                  {workspace.status === 'active' ? (
                    <button type="button" disabled={busy} className={SECONDARY} onClick={() => setSuspending(workspace)}>
                      {text({ en: 'Suspend', fr: 'Suspendre' })}
                    </button>
                  ) : (
                    <button
                      type="button"
                      disabled={busy}
                      className={SECONDARY}
                      onClick={() => void change(workspace, { status: 'active' }, text({ en: 'Access is back.', fr: 'L’accès est rétabli.' }))}
                    >
                      {text({ en: 'Give access back', fr: 'Rendre l’accès' })}
                    </button>
                  )}
                </div>
              </li>
            );
          })}
        </ul>
      )}
      {suspending && (
        <ConfirmDialog
          isOpen
          destructive
          loading={busy}
          onClose={() => setSuspending(null)}
          title={text({ en: `Suspend ${suspending.name}?`, fr: `Suspendre ${suspending.name} ?` })}
          description={text({
            en: 'Everyone in this workspace loses access at once. Nothing is deleted. You can give access back later.',
            fr: 'Toutes les personnes de cet espace perdent leur accès aussitôt. Rien n’est supprimé. Vous pourrez rendre l’accès plus tard.',
          })}
          confirmLabel={text({ en: 'Suspend', fr: 'Suspendre' })}
          cancelLabel={text({ en: 'Cancel', fr: 'Annuler' })}
          onConfirm={() => change(suspending, { status: 'suspended' }, text({ en: 'Workspace suspended.', fr: 'Espace suspendu.' }))}
        />
      )}
    </>
  );
}

export default function WorkspacesPage() {
  const text = useText();
  const me = useMe();
  return (
    <>
      <PageTitle lead={text({ en: 'Every customer, with its plan and its access.', fr: 'Chaque client, avec son offre et son accès.' })}>
        {text({ en: 'Workspaces', fr: 'Espaces' })}
      </PageTitle>
      {!me && <Rows />}
      {me && me.role !== 'super_admin' && <p>{text({ en: 'Only the AIROS operator can open this page.', fr: 'Seul l’opérateur AIROS peut ouvrir cette page.' })}</p>}
      {me?.role === 'super_admin' && <Workspaces />}
    </>
  );
}
