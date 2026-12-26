// Turns ../feature-registry.yaml into src/lib/registry.generated.json.
//   node scripts/build-registry.mjs           write the file
//   node scripts/build-registry.mjs --check   fail if it is wrong or out of date
import { existsSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import yaml from 'js-yaml';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const source = join(root, '..', 'feature-registry.yaml');
const target = join(root, 'src', 'lib', 'registry.generated.json');
const check = process.argv.includes('--check');

if (!existsSync(source)) {
  // A frontend-only build context has no YAML; the generated file is committed.
  console.warn('feature-registry.yaml not found; using the committed copy.');
  process.exit(check && existsSync(target) ? 0 : 1);
}

const STATUSES = ['available', 'public_beta', 'private_pilot', 'in_development', 'planned', 'research', 'disabled', 'deprecated'];
const ROLES = ['candidate', 'staff', 'admin', 'operator'];
const registry = yaml.load(readFileSync(source, 'utf8'));
const errors = [];
const expect = (ok, message) => ok || errors.push(message);
const bilingual = (value, where) => expect(value?.en && value?.fr, `${where}: needs en and fr`);

function routes(dir = join(root, 'src', 'app'), path = '') {
  return readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
    if (entry.isDirectory()) return routes(join(dir, entry.name), /^\(.*\)$/.test(entry.name) ? path : `${path}/${entry.name}`);
    return entry.name === 'page.tsx' ? [path || '/'] : [];
  });
}
const pages = new Set(routes());

const ids = new Set(registry.products.map((p) => p.id));
expect(ids.size === registry.products.length, 'product ids must be unique');
Object.entries(registry.groups).forEach(([id, name]) => bilingual(name, `group ${id}`));

function checkItem(item, where) {
  bilingual(item.name, where);
  expect(!item.route || pages.has(item.route), `${where}: no page at ${item.route}`);
  expect(!item.route || item.roles?.length, `${where}: a route needs roles`);
  (item.roles ?? []).forEach((role) => expect(ROLES.includes(role), `${where}: unknown role ${role}`));
}

for (const product of registry.products) {
  expect(registry.groups[product.group], `${product.id}: unknown group ${product.group}`);
  expect(STATUSES.includes(product.status), `${product.id}: unknown status ${product.status}`);
  expect(product.pains?.length, `${product.id}: names no pain point`);
  expect(product.status !== 'in_development' || product.note, `${product.id}: in_development needs a note on what is missing`);
  bilingual(product.summary, product.id);
  if (product.note) bilingual(product.note, `${product.id} note`);
  product.related.forEach((id) => expect(ids.has(id), `${product.id}: unknown related product ${id}`));
  for (const feature of product.features) {
    const where = `${product.id}.${feature.id}`;
    checkItem(feature, where);
    expect(STATUSES.includes(feature.status), `${where}: unknown status ${feature.status}`);
    expect(!feature.route || !['planned', 'research', 'disabled'].includes(feature.status), `${where}: ${feature.status} but linked in the menu`);
  }
}
registry.workspace.forEach((item) => checkItem(item, `workspace.${item.id}`));

const output = `${JSON.stringify(registry, null, 2)}\n`;
if (check) expect(existsSync(target) && readFileSync(target, 'utf8').replace(/\r\n/g, '\n') === output, 'registry.generated.json is out of date. Run: npm run registry');

if (errors.length) {
  console.error(`feature-registry.yaml has ${errors.length} problem(s):\n- ${errors.join('\n- ')}`);
  process.exit(1);
}
if (!check) writeFileSync(target, output);
console.log(`Registry ${check ? 'checked' : 'written'}: ${registry.products.length} products.`);
