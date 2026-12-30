"""Test vějíře k tisku (tools/vejir_tisk.py) na vymyšleném rodokmenu.

Z kořene repozitáře: python3 -I tests/vejir/test_vejir.py skills/rodokmen/tools   (potřebuje reportlab)
"""
import os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

TOOLS = os.path.abspath(sys.argv[1])
VYSLEDKY = []


def ma(nazev, ok, detail=""):
    VYSLEDKY.append(bool(ok))
    print(("OK  " if ok else "CHYBA ") + nazev + ("" if ok else f"\n    {detail}"))


def osoby(maxg, vynech=()):
    """Řídký rodokmen: každá linie končí jinde; vynechaná čísla i s předky chybí."""
    P = {}
    for k in range(1, 2 ** (maxg + 1)):
        g = k.bit_length() - 1
        if g and (k >> 1 not in P or k in vynech or (g > 3 and k * 7919 % 10 < 3)):
            continue
        P[k] = dict(n="Marie Magdalena Procházková" if k % 2 else "Jan Novák", y="" if k % 5 == 0 else f"{1980 - 28 * g}–po {2030 - 28 * g}",
                    st="prob" if k % 6 == 0 else "doc", f=[])
    return P


def spust(P, *prepinace):
    tmp = tempfile.mkdtemp(prefix="vejir_test_")
    try:
        os.makedirs(os.path.join(tmp, "data"))
        shutil.copytree(TOOLS, os.path.join(tmp, "tools"), ignore=shutil.ignore_patterns("__pycache__"))
        with open(os.path.join(tmp, "data", "osoby.py"), "w", encoding="utf-8") as f:
            f.write(f"P = {P!r}\nLINES = {{8: ('Novákovi', 'Sedláci.')}}\nSAME = {{}}\n")
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(tmp, "tools", "vejir_tisk.py"), os.path.join(tmp, "out"), *prepinace],
                           capture_output=True, text=True, encoding="utf-8", env={**os.environ, "PATH": ""})
        strany = {}
        for nazev in ("vejir_A3_4listy.pdf", "vejir_A1.pdf"):
            cesta = os.path.join(tmp, "out", nazev)
            if os.path.exists(cesta):
                with open(cesta, "rb") as f:
                    strany[nazev] = [tuple(round(float(x) / 72 * 25.4) for x in m) for m in
                                     re.findall(rb"/MediaBox \[ 0 0 ([\d.]+) ([\d.]+) \]", f.read())]
        return r, strany
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


PRIPADY = {"naležato": (osoby(11),), "na výšku": (osoby(8), "--na-vysku"), "do 6. generace": (osoby(11), "--generace", "6"),
           "bez matky": (osoby(7, vynech={3}),), "malý": (osoby(3),), "osamocený předek": ({**osoby(6), 2 ** 9: dict(n="Bez dítěte", y="", st="doc", f=[])},)}
with ThreadPoolExecutor(4) as ex:
    V = dict(zip(PRIPADY, ex.map(lambda a: spust(*a), PRIPADY.values())))
for nazev, a3, a1 in (("naležato", (420, 297), (841, 594)), ("na výšku", (297, 420), (594, 841)), ("do 6. generace", (420, 297), (841, 594)),
                      ("bez matky", (420, 297), (841, 594)), ("osamocený předek", (420, 297), (841, 594))):
    r, strany = V[nazev]
    ma(f"{nazev}: 4 listy A3 a jeden A1", r.returncode == 0 and strany == {"vejir_A3_4listy.pdf": [a3] * 4, "vejir_A1.pdf": [a1]}, (strany, r.stdout + r.stderr))
ma("--generace 6: 7 generací", "7 generací" in V["do 6. generace"][0].stdout, V["do 6. generace"][0].stdout)


def zaklad(nazev):
    m = re.search(r"písmo ([\d.]+) mm", V[nazev][0].stdout)
    return float(m[1]) if m else 0


ma("méně generací = větší písmo", zaklad("do 6. generace") > zaklad("naležato") > 0, (zaklad("do 6. generace"), zaklad("naležato")))
ma("malý rodokmen odkáže na fan_chart.py", V["malý"][0].returncode != 0 and "fan_chart.py" in V["malý"][0].stderr, V["malý"][0].stderr)
print(f"\n{sum(VYSLEDKY)} z {len(VYSLEDKY)} v pořádku")
sys.exit(0 if all(VYSLEDKY) else 1)
