/**
 * Product truth, generated from /feature-registry.yaml by `npm run registry`.
 * Do not write a status or a product name anywhere else.
 */
import data from './registry.generated.json';
import type { Locale } from '@/stores/locale-choice';

export type Status =
  | 'available'
  | 'public_beta'
  | 'private_pilot'
  | 'in_development'
  | 'planned'
  | 'research'
  | 'disabled'
  | 'deprecated';

export type Text = { en: string; fr: string };
export type Audience = 'candidate' | 'staff' | 'admin' | 'operator';

export type Feature = { id: string; name: Text; status: Status; route?: string; roles?: Audience[]; brain?: boolean };
export type Product = {
  id: string;
  name: string;
  group: string;
  status: Status;
  pains: string[];
  related: string[];
  summary: Text;
  note?: Text;
  features: Feature[];
};
export type WorkspaceItem = { id: string; name: Text; route: string; roles: Audience[] };

const registry = data as unknown as {
  groups: Record<string, Text>;
  products: Product[];
  workspace: WorkspaceItem[];
};

export const PRODUCTS = registry.products;
export const GROUPS = Object.entries(registry.groups).map(([id, name]) => ({
  id,
  name,
  products: PRODUCTS.filter((product) => product.group === id),
}));
export const WORKSPACE_ITEMS = registry.workspace;
export const productById = (id: string) => PRODUCTS.find((product) => product.id === id);

export const STATUS_LABEL: Record<Status, Text> = {
  available: { en: 'Available', fr: 'Disponible' },
  public_beta: { en: 'Public beta', fr: 'Bêta publique' },
  private_pilot: { en: 'Private pilot', fr: 'Pilote privé' },
  in_development: { en: 'In development', fr: 'En développement' },
  planned: { en: 'Planned', fr: 'Prévu' },
  research: { en: 'Research', fr: 'Recherche' },
  disabled: { en: 'Switched off', fr: 'Désactivé' },
  deprecated: { en: 'Retired', fr: 'Retiré' },
};

/** Public pages exist in English and French. Other languages fall back to English. */
export const pick = (text: Text, locale: Locale): string => (locale === 'fr' ? text.fr : text.en);

const AUDIENCES: Record<string, Audience[]> = {
  candidate: ['candidate'],
  recruiter: ['staff'],
  hiring_manager: ['staff'],
  interviewer: ['staff'],
  tenant_admin: ['staff', 'admin'],
  super_admin: ['operator'],
};

export type NavItem = { id: string; name: Text; route: string };
export type NavGroup = { id: string; name: Text | null; items: NavItem[] };

export const isCandidate = (role: string) => role === 'candidate';

/** The app menu for a role. It decides what is shown, never what is allowed: the API does that. */
export function navFor(role: string): NavGroup[] {
  const audiences = AUDIENCES[role] ?? [];
  const visible = <T extends { route?: string; roles?: Audience[] }>(items: T[]) =>
    items.filter((item): item is T & { route: string } => Boolean(item.route && item.roles?.some((r) => audiences.includes(r))));

  const products = PRODUCTS.map((product): NavGroup => {
    const name = product.name.replace('AIROS ', '');
    return { id: product.id, name: product.id === 'career' ? null : { en: name, fr: name }, items: visible(product.features) };
  });
  const workspace: NavGroup = { id: 'workspace', name: { en: 'Workspace', fr: 'Espace' }, items: visible(WORKSPACE_ITEMS) };
  return [...products, workspace].filter((group) => group.items.length > 0);
}

const ROUTES = [...PRODUCTS.flatMap((product) => product.features), ...WORKSPACE_ITEMS].flatMap((item) => item.route ?? []);
/** Reached from another screen, so not in the menu. /dashboard/dev answers 404 in production by itself. */
const UNLISTED = ['/dashboard/reviews', '/dashboard/ai-copilot', '/dashboard/dev'];
/** Unfinished screens that sit below a finished one. */
const CLOSED = [
  '/dashboard/admin/billing',
  '/dashboard/admin/dashboards',
  '/dashboard/admin/members',
  '/dashboard/admin/tags',
  '/dashboard/interviews/video',
  '/dashboard/settings/notifications',
];

/** A dashboard screen opens only when the registry gives it a route. A new page has to be registered first. */
export function isOpenScreen(pathname: string): boolean {
  const within = (route: string) => pathname === route || pathname.startsWith(`${route}/`);
  if (pathname === '/dashboard') return true;
  return !CLOSED.some(within) && [...ROUTES, ...UNLISTED].some((route) => route !== '/dashboard' && within(route));
}
