// Runs the SQL and tests without Docker, using PGlite (PostgreSQL inside Node).
// In any folder: npm i @electric-sql/pglite @electric-sql/pglite-postgis
// Then, from that same folder: node "<project>/database/tests/run.mjs"
import { createRequire } from 'node:module';
import { pathToFileURL, fileURLToPath } from 'node:url';
import { readFileSync } from 'node:fs';
import path from 'node:path';
const req = createRequire(path.join(process.cwd(), 'x.js'));
const load = (n) => import(pathToFileURL(req.resolve(n)).href);
const pick = (m, k) => m[k] ?? m.default[k];
const PGlite = pick(await load('@electric-sql/pglite'), 'PGlite');
const extensions = {
  postgis: pick(await load('@electric-sql/pglite-postgis'), 'postgis'),
  pg_trgm: pick(await load('@electric-sql/pglite/contrib/pg_trgm'), 'pg_trgm'),
  btree_gist: pick(await load('@electric-sql/pglite/contrib/btree_gist'), 'btree_gist'),
};
const db = await PGlite.create({ extensions });
const vars = {};

// Splits a file into statements, and understands the few psql commands we use.
function split(sql) {
  const out = []; let cur = '', i = 0;
  while (i < sql.length) {
    const rest = sql.slice(i); let m;
    if ((m = /^--[^\n]*/.exec(rest))) { i += m[0].length; continue; }
    if ((m = /^\$\$[\s\S]*?\$\$/.exec(rest)) || (m = /^'(?:[^']|'')*'/.exec(rest))) { cur += m[0]; i += m[0].length; continue; }
    if ((m = /^\\gset/.exec(rest))) { out.push({ sql: cur, gset: true }); cur = ''; i += m[0].length; continue; }
    if (!cur.trim() && (m = /^\\[^\r\n]*/.exec(rest))) { out.push({ meta: m[0].trim() }); i += m[0].length; continue; }
    if (sql[i] === ';') { if (cur.trim()) out.push({ sql: cur }); cur = ''; i++; continue; }
    cur += sql[i++];
  }
  if (cur.trim()) out.push({ sql: cur });
  return out;
}
const val = (k) => { if (!(k in vars)) throw new Error('unset variable ' + k); return vars[k]; };
const fill = (s) => s.split(/(\$\$[\s\S]*?\$\$)/).map((p, i) => i % 2 ? p : p
  .replace(/(?<!:):'(\w+)'/g, (_, k) => "'" + String(val(k)).replaceAll("'", "''") + "'")
  .replace(/(?<!:):([a-z]\w*)/g, (_, k) => (k in vars ? vars[k] : ':' + k))).join('');

const here = path.dirname(fileURLToPath(import.meta.url));
for (const f of ['../01_schema.sql', '../02_functions.sql', '../03_security.sql', '../04_accounts_and_guest.sql', '../06_alerts_and_moves.sql', '../07_privacy.sql', '../08_workers.sql', '../09_city.sql', '../10_messages.sql', '../11_neha.sql', '../12_reports.sql', '../13_calls.sql', '../14_office.sql', '../15_phone_and_photo.sql', '../16_ward_covers.sql', '../17_switches.sql', '../18_hearing_trial.sql', 'isolation_test.sql']) {
  for (const s of split(readFileSync(path.join(here, f), 'utf8'))) {
    if (s.meta) {
      const m = /^\\set (\w+)\s+(\S+)/.exec(s.meta); if (m) vars[m[1]] = m[2];
      if (s.meta.startsWith('\\echo')) console.log(s.meta.slice(5).trim());
      continue;
    }
    const q = fill(s.sql);
    try {
      const r = await db.query(q);
      if (s.gset) { if (r.rows.length !== 1) throw new Error('gset needs one row'); Object.assign(vars, r.rows[0]); }
      else if (r.rows[0] && 'passed_checks' in r.rows[0]) console.log('checks passed:', r.rows[0].passed_checks);
    } catch (e) { console.error(`\n${f}: ${e.message}\n${q.trim().slice(0, 400)}`); process.exit(1); }
  }
  console.log('done', f);
}
console.log((await db.query('select version() v')).rows[0].v);
process.exit(0);
