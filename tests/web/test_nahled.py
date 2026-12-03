"""Test náhledu obrázků (template/web/src/lib/nahled.ts): klik na obrázek ho ukáže v okně nad stránkou.

Spustí jednotkové testy v Node (logika i falešný DOM) a ověří, že ho šablona opravdu zapojuje do každé stránky
(Base.astro) a má pro něj styl. Potřebuje Node.js ≥ 22.18 (spouští TypeScript přímo).
Z kořene repozitáře:
  python3 -I tests/web/test_nahled.py skills/rodokmen
"""
import os, subprocess, sys

SKILL = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "skills/rodokmen")
WEB = os.path.join(SKILL, "template", "web")
vysledky = []


def check(nazev, ok, detail=""):
    vysledky.append(bool(ok))
    print(f"[{'OK ' if ok else 'CHYBA'}] {nazev}{'' if ok else '  ' + str(detail)[:1500]}", flush=True)


r = subprocess.run(["node", "--test", "src/lib/nahled.test.ts"], cwd=WEB, capture_output=True, text=True)
check("jednotkové testy nahled.test.ts projdou", r.returncode == 0, r.stdout + r.stderr)

base = open(os.path.join(WEB, "src", "layouts", "Base.astro"), encoding="utf-8").read()
check("Base.astro načítá náhled pro všechny stránky", "from '../lib/nahled.ts'" in base and "init(document)" in base)

css = open(os.path.join(WEB, "src", "styles", "global.css"), encoding="utf-8").read()
for sel in ("dialog.nahled", "dialog.nahled::backdrop", "dialog.nahled.plna", "body.nahled-otevren"):
    check(f"global.css má styl {sel}", sel in css)

pkg = open(os.path.join(WEB, "package.json"), encoding="utf-8").read()
check("npm test spouští i nahled.test.ts (src/lib/*.test.ts)", "src/lib/*.test.ts" in pkg)

print(f"\n{sum(vysledky)}/{len(vysledky)} v pořádku")
sys.exit(0 if all(vysledky) else 1)
