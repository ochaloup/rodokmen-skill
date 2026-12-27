// Sloučí malé soubory webu do balíků kvůli limitu 20 000 souborů Cloudflare; prohlížeči je rozbaluje cloudflare/worker.js.
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";

// Balík: délka hlavičky (uint32 LE), hlavička JSON { název: [začátek, délka] }, obsahy za sebou.
function balik(cesta, polozky) {
  const rejstrik = {};
  let od = 0;
  for (const [nazev, obsah] of polozky) {
    rejstrik[nazev] = [od, obsah.length];
    od += obsah.length;
  }
  const hlavicka = Buffer.from(JSON.stringify(rejstrik));
  const delka = Buffer.alloc(4);
  delka.writeUInt32LE(hlavicka.length);
  writeFileSync(cesta, Buffer.concat([delka, hlavicka, ...polozky.map(([, obsah]) => obsah)]));
}

function sluc(popis, zdroj, cil, polozky, klic) {
  const skupiny = new Map();
  for (const [nazev, soubor] of polozky) {
    const k = klic(nazev);
    if (!skupiny.has(k)) skupiny.set(k, []);
    skupiny.get(k).push([nazev, readFileSync(soubor)]);
  }
  rmSync(cil, { recursive: true, force: true });
  mkdirSync(cil, { recursive: true });
  for (const [k, p] of skupiny) balik(`${cil}/${k}.balik`, p);
  rmSync(zdroj, { recursive: true });
  console.log(`${popis}: ${polozky.length} souborů sloučeno do ${skupiny.size} balíků.`);
}

// Stejný výpočet je v cloudflare/worker.sablona.js (FNV-1a, poslední bajt).
export function skupina(nazev) {
  let h = 0x811c9dc5;
  for (const b of new TextEncoder().encode(nazev)) h = Math.imul(h ^ b, 0x01000193);
  return (h & 255).toString(16).padStart(2, "0");
}

if (import.meta.main ?? process.argv[1]?.endsWith("sloucit.mjs")) {
  const FRAGMENTY = "dist/pagefind/fragment", ZAPISY = "dist/zdroj";
  if (!existsSync(FRAGMENTY)) {
    console.error(`CHYBA: chybí ${FRAGMENTY} – nejdřív \`npm run build\`.`);
    process.exit(1);
  }
  sluc("Hledání", FRAGMENTY, "dist/pagefind/baliky", readdirSync(FRAGMENTY).sort().map((f) => [f, `${FRAGMENTY}/${f}`]), (f) => {
    const m = /^[a-z]+(?:-[a-z]+)?_([0-9a-f]{2})[0-9a-f]*\.pf_fragment$/.exec(f);
    if (!m) throw new Error(`Neznámý název úryvku: ${f}`);
    return m[1];
  });
  if (existsSync(ZAPISY)) sluc("Zápisy", ZAPISY, "dist/baliky/zdroj", readdirSync(ZAPISY).sort().map((f) => [f, `${ZAPISY}/${f}/index.html`]), skupina);
}
