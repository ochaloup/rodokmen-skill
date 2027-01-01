"""Spustí testy skillu: každý příkazem, který má ve své hlavičce; test bez příkazu v hlavičce bez argumentů.

Z kořene repozitáře (pytest a reportlab si uv půjčí, nic neinstaluje):
  uv run --no-project --with pytest --with reportlab python tests/spust.py [část názvu …]
Testy brzdy měří čas, proto běží samy po ostatních.
"""
import os, re, shlex, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from glob import glob

os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def prikaz(test):
    if test.endswith(".mjs"):
        return ["node", test]
    with open(test, encoding="utf-8") as f:
        m = re.search(r"python3? (-.*?" + re.escape(test) + r"[^\n]*?)(?:\s{2,}|\"\"\"|`|$)", f.read(), re.M)
    return [sys.executable, *(shlex.split(m[1]) if m else ["-I", "-X", "utf8", test])]


def spust(test):
    od = time.time()
    try:
        r = subprocess.run(prikaz(test), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
        kod, vystup = r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        kod, vystup = "čas", "nedoběhl do 15 minut"
    print(f"{'OK   ' if kod == 0 else 'CHYBA'} {test} ({time.time() - od:.0f} s)", flush=True)
    if kod != 0:
        print("      " + " ".join(prikaz(test)[1:]) + "\n      " + "\n      ".join(vystup.strip().splitlines()[-25:]), flush=True)
    return kod == 0


testy = [t.replace(os.sep, "/") for t in sorted(glob("tests/*/test_*.py") + glob("tests/*/test_*.mjs"))]
testy = [t for t in testy if len(sys.argv) < 2 or any(a in t for a in sys.argv[1:])]
if not testy:
    sys.exit("žádný test neodpovídá")
with ThreadPoolExecutor(4) as p:
    vysledky = list(p.map(spust, [t for t in testy if "/brzda/" not in t]))
vysledky += [spust(t) for t in testy if "/brzda/" in t]
print(f"\n{sum(vysledky)} z {len(vysledky)} testů v pořádku")
sys.exit(0 if all(vysledky) else 1)
