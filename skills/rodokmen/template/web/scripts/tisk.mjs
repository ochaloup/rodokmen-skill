// Vějíř k tisku na 4 listy A3 (stránka /vejir/tisk/) – spouští se před každým nasazením, aby PDF odpovídalo vějíři na webu.
// Když se data ani nástroje nezměnily, nechá hotové soubory. PDF dělá ../tools/vejir_tisk.py s knihovnou reportlab.
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { copyFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const koren = fileURLToPath(new URL("../../", import.meta.url));
const SLOZKA = join(koren, "web/public/tisk"), INFO = join(koren, "web/src/generated/tisk.json");
const ZDROJE = ["data/osoby.py", "data/web.json", "tools/vejir_tisk.py", "tools/fan_chart.py", "web/scripts/tisk.mjs"];
const VELKE_PISMO = 10;   // nejstarší generace verze s větším písmem

const otisk = createHash("sha256");
for (const z of ZDROJE) if (existsSync(join(koren, z))) otisk.update(readFileSync(join(koren, z)));
const ted = otisk.digest("hex");
if (existsSync(INFO)) {
  const info = JSON.parse(readFileSync(INFO, "utf8"));
  if (info.otisk === ted && info.verze.every((v) => existsSync(join(SLOZKA, v.soubor)))) {
    console.log("Vějíř k tisku: beze změny.");
    process.exit(0);
  }
}
rmSync(SLOZKA, { recursive: true, force: true });   // starý vějíř by neodpovídal webu
rmSync(INFO, { force: true });

const python = [process.env.RODOKMEN_TISK_PYTHON, join(koren, "pracovni/venv_tisk/bin/python"), join(koren, "pracovni/venv_tisk/Scripts/python.exe"),
  "python3", "python"].find((p) => p && spawnSync(p, ["-I", "-c", "import reportlab"], { stdio: "ignore" }).status === 0);
if (!python) {
  console.log("POZOR: vějíř k tisku se nevytvořil, chybí knihovna reportlab (reference/web.md → Vějíř jako plakát). Web bude bez stránky /vejir/tisk/.");
  process.exit(0);
}

function vyrob(soubor, prepinace) {
  const tmp = mkdtempSync(join(tmpdir(), "tisk-"));
  try {
    const r = spawnSync(python, ["-I", "-X", "utf8", join(koren, "tools/vejir_tisk.py"), tmp, "--bez-png", ...prepinace], { encoding: "utf8" });
    if (r.status !== 0) return { chyba: (r.stderr || String(r.error ?? "")).trim() };
    const m = /(\d+) polí, (\d+) generací, cílové nejmenší písmo [\d.]+ mm = ([\d.]+) b\./.exec(r.stdout);
    mkdirSync(SLOZKA, { recursive: true });
    copyFileSync(join(tmp, "vejir_A3_4listy.pdf"), join(SLOZKA, soubor));
    return { soubor, osob: +m[1], generaci: +m[2], pismo: +m[3], velikost: statSync(join(SLOZKA, soubor)).size };
  } finally {
    rmSync(tmp, { recursive: true, force: true });
  }
}

const vse = vyrob("vejir-vsechny-generace.pdf", []);
if (vse.chyba) {
  const maly = vse.chyba.includes("fan_chart.py");   // méně než 6 generací, vějíř se vejde na jeden list
  console.log(maly ? "Vějíř k tisku na 4 listy: rodokmen je na něj zatím malý." : `POZOR: vějíř k tisku se nevytvořil: ${vse.chyba.split("\n").pop()}`);
  process.exit(0);
}
const verze = [vse];
if (vse.generaci > VELKE_PISMO + 1) {
  const velke = vyrob("vejir-velke-pismo.pdf", ["--generace", String(VELKE_PISMO)]);
  if (velke.chyba) console.log(`POZOR: vějíř s větším písmem se nevytvořil: ${velke.chyba.split("\n").pop()}`);
  else verze.push(velke);
}
writeFileSync(INFO, JSON.stringify({ otisk: ted, datum: new Date().toISOString().slice(0, 10), verze }, null, 1));
console.log(`Vějíř k tisku: ${verze.map((v) => `${v.soubor} (${v.generaci} generací, ${(v.velikost / 1e6).toFixed(1)} MB)`).join(", ")}`);
