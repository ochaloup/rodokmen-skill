// Brána Cloudflare: části souboru (Range) a přihlášení. Spuštění: node tests/web/test_worker.mjs
import assert from 'node:assert';
import { readFileSync } from 'node:fs';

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
console.log('brána Cloudflare: v pořádku');
