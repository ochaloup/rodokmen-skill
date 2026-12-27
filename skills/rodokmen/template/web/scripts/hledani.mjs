// Rejstřík hledání (Pagefind). Dlouhé stránky (Base hledani="casti") dává po částech, ať hledání nestahuje celou stránku.
import { readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { close, createIndex } from "pagefind";

const CAST = 50000;   // znaků textu na jednu část
const ENTITY = { amp: "&", lt: "<", gt: ">", quot: '"', nbsp: " " };
const text = (h) => h.replace(/<(script|style)\b.*?<\/\1>/gs, " ").replace(/<[^>]+>/g, " ")
  .replace(/&(?:#(\d+)|#x([0-9a-f]+)|(\w+));/gi, (c, d, x, n) => (d ? String.fromCodePoint(+d) : x ? String.fromCodePoint(parseInt(x, 16)) : ENTITY[n] ?? c))
  .replace(/\s+/g, " ").trim();
const over = ({ errors, ...r }) => {
  if (errors?.length) throw new Error(errors.join("; "));
  return r;
};

const { index } = over(await createIndex());
const { page_count } = over(await index.addDirectory({ path: "dist" }));

let casti = 0;
for (const f of readdirSync("dist", { recursive: true })) {
  if (!f.endsWith("index.html")) continue;
  const cesta = join("dist", f);
  let html = readFileSync(cesta, "utf8");
  if (!/<main[^>]* data-hledani-casti/.test(html)) continue;
  html = html.replace(/<tr>(\s*<td>)([A-Z]?\d+[a-z]?)(<\/td>)/g, '<tr id="r-$2">$1$2$3');
  writeFileSync(cesta, html);
  const url = "/" + f.replaceAll("\\", "/").replace(/index\.html$/, "");
  const hlavni = html.slice(html.search(/<main\b/), html.indexOf("</main>"));
  const nazev = text(/<h1[^>]*>(.*?)<\/h1>/s.exec(hlavni)?.[1] ?? url);
  let cast = { kotva: "", titul: nazev, text: "" };
  const uloz = async () => {
    if (!cast.text) return;
    over(await index.addCustomRecord({ url: url + cast.kotva, content: cast.text, language: "cs", meta: { title: cast.titul } }));
    casti++;
  };
  for (const kus of hlavni.split(/(?=<(?:h2|h3|tr)\b[^>]* id=")/)) {
    const m = /^<(h2|h3|tr)\b[^>]* id="([^"]+)"/.exec(kus);
    const t = text(kus);
    if (m && (m[1] !== "tr" || cast.text.length + t.length > CAST)) {
      await uloz();
      const popis = m[1] === "tr" ? `od řádku ${m[2].slice(2)}` : text(/<h[23][^>]*>(.*?)<\/h[23]>/s.exec(kus)?.[1] ?? "");
      cast = { kotva: `#${m[2]}`, titul: `${nazev} – ${popis}`, text: "" };
    }
    cast.text += (cast.text ? " " : "") + t;
  }
  await uloz();
}
over(await index.writeFiles({ outputPath: "dist/pagefind" }));
await close();
// Rozhraní jinak stahuje rejstřík po každém písmenu („Boř“, „Bořit“), což dělá až třetinu přenesených dat.
const ui = "dist/pagefind/pagefind-ui.js", puvodni = readFileSync(ui, "utf8");
const bezPreload = puvodni.replace(/,\w+\.preload\(\w+,\{filters:\w+\}\)/, "");
if (bezPreload === puvodni) throw new Error("pagefind-ui.js: volání preload nenalezeno (jiná verze Pagefind?)");
writeFileSync(ui, bezPreload);
console.log(`Hledání: ${page_count} stránek, ${casti} částí dlouhých stránek.`);
