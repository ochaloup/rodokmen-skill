// Použití: node nahled_hd.mjs <scena.html> <složka> <krok s | čas čas …> – snímky 1920×1080 ze scény na plátně
import { chromium } from 'playwright';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
const [html, slozka, ...cisla] = process.argv.slice(2);
const b = await chromium.launch({ channel: 'chrome', args: ['--allow-file-access-from-files'] });
const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
p.on('pageerror', e => console.error('CHYBA:', e.message)); p.on('console', m => m.type() === 'error' && console.error('CHYBA:', m.text()));
await p.goto(pathToFileURL(resolve(html)).href);
await p.waitForFunction(() => window.DELKA > 0, null, { timeout: 30000 });
const d = await p.evaluate(() => window.DELKA);
console.log('délka', d, JSON.stringify(await p.evaluate(() => window.CASY)));
const casy = cisla.length === 1 ? Array.from({ length: Math.floor(d / Number(cisla[0])) }, (_, i) => i * Number(cisla[0])) : cisla.map(Number);
for (const t of casy) { await p.evaluate(x => window.seek(x), t); await p.screenshot({ path: `${slozka}/n_${String(t.toFixed(1)).padStart(5, '0')}.jpg`, type: 'jpeg', quality: 88 }); }
await b.close();
