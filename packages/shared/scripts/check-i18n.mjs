import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const en = JSON.parse(fs.readFileSync(path.join(__dirname, '../i18n/en.json'), 'utf8'));
const hi = JSON.parse(fs.readFileSync(path.join(__dirname, '../i18n/hi.json'), 'utf8'));

function flatten(obj, prefix = '') {
  const out = {};
  for (const [k, v] of Object.entries(obj)) {
    const key = prefix ? `${prefix}.${k}` : k;
    if (v && typeof v === 'object' && !Array.isArray(v)) {
      Object.assign(out, flatten(v, key));
    } else {
      out[key] = String(v);
    }
  }
  return out;
}

const enFlat = flatten(en);
const hiFlat = flatten(hi);

const enKeys = Object.keys(enFlat).sort();
const hiKeys = Object.keys(hiFlat).sort();

const missingInHi = enKeys.filter((k) => !(k in hiFlat));
const missingInEn = hiKeys.filter((k) => !(k in enFlat));

if (missingInHi.length || missingInEn.length) {
  console.error('Translation key mismatch:', { missingInHi, missingInEn });
  process.exit(1);
}

// AGENTS.md banned technical words in user-facing text
const banned = /\b(API|server|backend|database|sync|payload|token|null|error code|AI)\b/i;
const hits = [];
for (const [lang, dict] of [['en', enFlat], ['hi', hiFlat]]) {
  for (const [k, v] of Object.entries(dict)) {
    const m = v.match(banned);
    if (m) hits.push({ lang, key: k, word: m[0], value: v });
  }
}

if (hits.length) {
  console.error('Banned technical words found in translations:', hits);
  process.exit(1);
}

console.log(`i18n check OK: ${enKeys.length} keys matched in en.json & hi.json, 0 banned words.`);
