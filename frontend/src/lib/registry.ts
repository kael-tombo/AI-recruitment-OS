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
