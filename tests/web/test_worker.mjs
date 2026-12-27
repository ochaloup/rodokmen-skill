// Brána Cloudflare: části souboru (Range) a přihlášení. Spuštění: node tests/web/test_worker.mjs
import assert from 'node:assert';
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const sablona = readFileSync(new URL('../../skills/rodokmen/template/web/cloudflare/worker.sablona.js', import.meta.url), 'utf8');
const brana = async (hash, otevreny) => (await import('data:text/javascript;base64,' +
  Buffer.from(sablona.replace('{{HASH}}', hash).replace('{{OTEVRENY}}', otevreny)).toString('base64'))).default;
const V = Uint8Array.from({ length: 1000 }, (_, i) => i % 251);
const n = V.length;
const env = { ASSETS: { fetch: async () => new Response(V, { headers: { 'content-type': 'video/mp4', etag: '"x"' } }) } };
const dotaz = (w, headers) => w.fetch(new Request('http://x/v.mp4', { headers }), env);

const w = await brana('', 'true');
for (const [range, stav, cr, od, po] of [
  ['bytes=0-99', 206, `bytes 0-99/${n}`, 0, 100],
  ['bytes=500-', 206, `bytes 500-999/${n}`, 500, n],
  ['bytes=-10', 206, `bytes 990-999/${n}`, 990, n],
  ['bytes=5-99999', 206, `bytes 5-999/${n}`, 5, n],
  [`bytes=${n}-`, 416, `bytes */${n}`, 0, 0],
  ['bytes=0-1,5-6', 200, null, 0, n],
]) {
  const r = await dotaz(w, { range });
  assert.equal(r.status, stav, range);
  assert.equal(r.headers.get('content-range'), cr, range);
  assert.deepEqual(new Uint8Array(await r.arrayBuffer()), V.slice(od, po), range);
}
const cely = await dotaz(w, {});
assert.equal(cely.status, 200);
assert.equal(cely.headers.get('accept-ranges'), 'bytes');
assert.equal((await dotaz(w, { range: 'bytes=0-9', 'if-range': '"jiny"' })).status, 200);
assert.equal((await dotaz(w, { range: 'bytes=0-9', 'if-range': '"x"' })).status, 206);

const zamcena = await brana('abc', 'false');
assert.equal((await dotaz(zamcena, { range: 'bytes=0-9' })).status, 401);
assert.equal((await dotaz(zamcena, { range: 'bytes=0-9', cookie: 'rodokmen=abc' })).status, 206);
// Balíky ze scripts/sloucit.mjs: brána vydá jen žádaný kus a jen přihlášenému.
const WEB = new URL('../../skills/rodokmen/template/web/', import.meta.url).pathname;
const tmp = mkdtempSync(join(tmpdir(), 'baliky-'));
const zapisy = { lhota_krest_jan_1771: 'Žofie ěšč', lhota_snatek_1790: 'druhá', 'zápis é': 'třetí' };
const uryvky = { 'cs_ab12.pf_fragment': 'první', 'cs_ab99.pf_fragment': 'jiný' };
for (const [k, v] of Object.entries(zapisy)) { mkdirSync(join(tmp, 'dist/zdroj', k), { recursive: true }); writeFileSync(join(tmp, 'dist/zdroj', k, 'index.html'), v); }
mkdirSync(join(tmp, 'dist/pagefind/fragment'), { recursive: true });
for (const [k, v] of Object.entries(uryvky)) writeFileSync(join(tmp, 'dist/pagefind/fragment', k), v);
execFileSync('node', [join(WEB, 'scripts/sloucit.mjs')], { cwd: tmp });
assert(!existsSync(join(tmp, 'dist/zdroj')) && !existsSync(join(tmp, 'dist/pagefind/fragment')));
const disk = { ASSETS: { fetch: async (r) => { const f = join(tmp, 'dist', new URL(r.url).pathname); return existsSync(f) && !f.endsWith('/') ? new Response(readFileSync(f)) : new Response('404', { status: 404 }); } } };
const stranka = (cesta, cookie = 'rodokmen=abc') => zamcena.fetch(new Request('http://x' + cesta, { headers: { cookie } }), disk);
for (const [k, v] of Object.entries(zapisy)) {
  const r = await stranka(`/zdroj/${encodeURIComponent(k)}/`);
  assert.equal(r.status, 200); assert.equal(await r.text(), v); assert.match(r.headers.get('content-type'), /text\/html/);
}
for (const [k, v] of Object.entries(uryvky)) assert.equal(await (await stranka(`/pagefind/fragment/${k}`)).text(), v);
assert.equal((await stranka('/zdroj/lhota_snatek_1790')).headers.get('location'), '/zdroj/lhota_snatek_1790/');
for (const c of ['/zdroj/neni/', '/zdroj/constructor/', '/pagefind/fragment/cs_ab00.pf_fragment']) assert.equal((await stranka(c)).status, 404, c);
assert.equal((await stranka('/zdroj/lhota_snatek_1790/', '')).status, 401);
rmSync(join(tmp, 'dist/baliky'), { recursive: true });
mkdirSync(join(tmp, 'dist/pagefind/fragment')); writeFileSync(join(tmp, 'dist/pagefind/fragment/cs_ab12.pf_fragment'), 'x');
execFileSync('node', [join(WEB, 'scripts/sloucit.mjs')], { cwd: tmp });   // projekt bez zápisů
rmSync(tmp, { recursive: true });
console.log('brána Cloudflare: v pořádku');
