// Použití: node render_hd.mjs <scena.html> <vystup.mp4> [--casti 5] – 1920×1080 bez zvuku, části běží vedle sebe
import { chromium } from 'playwright';
import { spawn, execFileSync } from 'node:child_process';
import { writeFileSync, rmSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
const [html, out, , pocet = '5'] = process.argv.slice(2);
const fps = 30, N = Number(pocet);
const casti = Array.from({ length: N }, (_, i) => resolve(`${out}.${i}.mp4`));
async function cast(i) {
  const b = await chromium.launch({ channel: 'chrome' });
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  p.on('pageerror', e => { console.error('CHYBA:', e.message); process.exit(1); });
  await p.goto(pathToFileURL(resolve(html)).href);
  await p.waitForFunction(() => window.DELKA > 0);
  const celkem = Math.round(await p.evaluate(() => window.DELKA) * fps), od = Math.floor(celkem * i / N), po = Math.floor(celkem * (i + 1) / N);
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', String(fps), '-i', '-', '-vf', 'scale=in_range=pc:out_range=tv', '-c:v', 'libx264', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-crf', '22', casti[i]], { stdio: ['pipe', 'ignore', 'inherit'] });
  const hotovo = new Promise(r => ff.on('close', r));
  for (let k = od; k < po; k++) {
    await p.evaluate(t => window.seek(t), k / fps);
    if (!ff.stdin.write(await p.screenshot({ type: 'jpeg', quality: 96 }))) await new Promise(r => ff.stdin.once('drain', r));
  }
  ff.stdin.end();
  if (await hotovo) throw new Error(`část ${i} selhala`);
  await b.close();
}
await Promise.all(casti.map((_, i) => cast(i)));
writeFileSync(`${out}.txt`, casti.map(c => `file '${c}'\n`).join(''));
execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', `${out}.txt`, '-c', 'copy', '-movflags', '+faststart', out]);
for (const c of [...casti, `${out}.txt`]) rmSync(c);
console.log('hotovo', out);
