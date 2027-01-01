"""Test exportu webu (tools/export_web.py): obce na časové ose, stránka obce, nesezdaní rodiče, odkazy v zajímavostech.

Z kořene repozitáře, složka nástrojů je argument:
  python3 -I tests/export/test_export.py skills/rodokmen/tools
  (Windows: python -I -X utf8 …)
Funkce testuje přímo; výběr sňatku rodiny a časovou osu obce přes celý export na dočasném projektu s vymyšlenou
rodinou (šablona data/ + vlastní osoby.py). Nic nestahuje, jen standardní knihovna.
"""
import json, os, re, shutil, subprocess, sys, tempfile

TOOLS = os.path.abspath(sys.argv[1])
SKILL = os.path.dirname(TOOLS)
PY = [sys.executable, "-I", "-X", "utf8"]
sys.path.insert(0, TOOLS)
import export_web  # noqa: E402

VYSLEDKY = []


def ma(nazev, ok, detail=""):
    VYSLEDKY.append(bool(ok))
    print(("OK  " if ok else "CHYBA ") + nazev)
    if not ok and detail:
        print("    " + str(detail).replace("\n", "\n    "))


# vlastni_zminka: obec kmotra, svědka nebo porodní báby není událost osoby
rx = re.compile("Holic")
for fakt, cekam in (("* 1900 Holice čp. 5", True),
                    ("* 1900 Lhota; kmotr Josef Malý z Holic", False),
                    ("* 1900 Lhota (kmotr Josef Malý z Holic)", False),
                    ("* 1900 Lhota, porodní bába Anna Hrubá z Holic", False),
                    ("* 1900 Lhota, svědek Jan Malý z Holic", False),
                    ("* 1900 Lhota (kmotr Josef Malý z Lhoty); † 1950 Holice", True),
                    ("× 1920 Holice, Marie Králová (svědek Jan Malý z Lhoty)", True)):
    ma(f"vlastni_zminka „{fakt}“ → {cekam}", export_web.vlastni_zminka(rx, fakt) == cekam)


# autolink: první zmínka v oddílu, pády, jmenovci jen s rokem, žijící ne, obec jen se stránkou
def osoba(slug, name, sex, note=""):
    return dict(slug=slug, name=name, sex=sex, note=note)


LIDE = {s: o for s, o in ((o["slug"], o) for o in (
    osoba("jan-novak-1801", "Jan Novák", "M"), osoba("jan-novak-1830", "Jan Novák", "M"),
    osoba("anna-novakova", "Anna Nováková", "F"), osoba("josef-maly", "Josef Malý", "M"),
    osoba("petr-novak", "Petr Novák", "M", "Žijící – údaje jen základní.")))}
MISTA = [("Holic", "/stranka/holice/", "Holice")]
TEXT = ("## Svatba v Holicích\n"
        "Anně Novákové bylo dvacet. Anna Nováková se vdala v Holicích. Svědčil Josef Malý.\n"
        "Jan Novák (1801) byl otec, Jan Novák bez roku se nepropojí. Petr Novák žije.\n"
        "## Druhý oddíl\n"
        "Josefa Malého pak potkali znovu, viz [Holice](/stranka/holice/).\n")
out = export_web.autolink(TEXT, LIDE, MISTA)
ma("nadpis zůstane bez odkazu", "## Svatba v Holicích\n" in out, out)
ma("osoba ve 3. pádě („Anně Novákové“)", "[Anně Novákové](/osoba/anna-novakova/)" in out, out)
ma("druhá zmínka v témže oddílu bez odkazu", "Anna Nováková se vdala" in out, out)
ma("obec se stránkou při první zmínce", "[Holicích](/stranka/holice/)" in out, out)
ma("muž v 1. pádě („Josef Malý“)", "[Josef Malý](/osoba/josef-maly/)" in out, out)
ma("jmenovec s rokem v závorce", "[Jan Novák](/osoba/jan-novak-1801/) (1801)" in out, out)
ma("jmenovec bez roku bez odkazu", "Jan Novák bez roku" in out, out)
ma("žijící osoba bez odkazu", "Petr Novák žije" in out and "petr-novak" not in out, out)
ma("nový oddíl propojí znovu (2. pád „Josefa Malého“)", "[Josefa Malého](/osoba/josef-maly/)" in out, out)
ma("existující odkaz se nezdvojí", out.count("/stranka/holice/") == 2 and "[[" not in out, out)
out = export_web.autolink("Narodil se v Petrovicích. Pak žil z Petrovic.\n", {}, [("Petrovic[^k]", "/misto/petrovice/", "Petrovice")])
ma("příběh osoby: jen obce, bez osob", out == "Narodil se v [Petrovicích](/misto/petrovice/). Pak žil z Petrovic.\n", out)
out = export_web.autolink("Zápis je v Červené knize. Žil v Červené.\n", {}, [("Červen(?:á|é)\\b", "/misto/cervena/", "Červená")])
ma("kniha se jménem obce bez odkazu", out == "Zápis je v Červené knize. Žil v [Červené](/misto/cervena/).\n", out)
out = export_web.autolink("Pocházel z Petrovic. Dál nic.\n", {}, [("Petrovic[^k]", "/misto/petrovice/", "Petrovice")])
ma("odkaz nebere znak za slovem (vzor „Petrovic[^k]“)", "z [Petrovic](/misto/petrovice/). Dál" in out, out)
PL = [(r"Plzen(ec|ce|ci)\b", "/misto/stary-plzenec/", "Starý Plzenec")]
out = export_web.autolink("Vdala se ve Starém Plzenci.\n", {}, PL)
ma("víceslovná obec celá („Starém Plzenci“)", "ve [Starém Plzenci](/misto/stary-plzenec/)." in out, out)
out = export_web.autolink("Šel do Plzence a pak z Plzně.\n", {}, PL)
ma("víceslovná obec bez přívlastku v textu", "do [Plzence](/misto/stary-plzenec/) a" in out, out)
out = export_web.autolink("Na starém Plzenci.\n", {}, PL)
ma("malé písmeno před názvem se nepřibere", "starém [Plzenci]" in out, out)
out = export_web.autolink("Byl z Horní Sloupnice, ženil se v Dolní Sloupnici.\n", {}, [("Sloupnic", "/misto/dolni-sloupnice/", "Dolní Sloupnice")])
ma("jiná ves s jiným přívlastkem bez odkazu („Horní Sloupnice“)",
   "z Horní Sloupnice, ženil se v [Dolní Sloupnici](/misto/dolni-sloupnice/)." in out, out)
out = export_web.autolink("<h2 id=\"r\">Rod z Holic</h2>\n\nŽili v Holicích.\n\n<h2 id=\"s\">Druhý rod</h2>\n\nTaké v Holicích.\n", {}, MISTA)
ma("příběh rodu: nadpis <h2> bez odkazu, oddíl od <h2>",
   "Rod z Holic</h2>" in out and out.count("[Holicích](/stranka/holice/)") == 2, out)


# celý export: rodina nesezdaných rodičů a časová osa obce
def export(P, mista):
    tmp = tempfile.mkdtemp(prefix="export_test_")
    try:
        shutil.copytree(os.path.join(SKILL, "template", "data"), os.path.join(tmp, "data"))
        with open(os.path.join(tmp, "data", "osoby.py"), "w", encoding="utf-8") as f:
            f.write(f"P = {P!r}\nLINES = {{}}\nSIDE = []\nISSUES = []\nHYPOTEZY = []\nSAME = {{}}\n")
        with open(os.path.join(tmp, "data", "mista.json"), "w", encoding="utf-8") as f:
            json.dump(mista, f, ensure_ascii=False)
        os.makedirs(os.path.join(tmp, "tools"))
        for nastroj in os.listdir(TOOLS):
            if nastroj.endswith(".py"):
                shutil.copy(os.path.join(TOOLS, nastroj), os.path.join(tmp, "tools"))
        shutil.copytree(os.path.join(SKILL, "template", "web"), os.path.join(tmp, "web"),
                        ignore=shutil.ignore_patterns("node_modules", "dist", ".astro"))
        r = subprocess.run(PY + [os.path.join(tmp, "tools", "export_web.py")], capture_output=True, text=True,
                           encoding="utf-8", cwd=os.path.join(tmp, "web"))
        if r.returncode:
            return None, r.stdout + r.stderr
        with open(os.path.join(tmp, "web", "src", "data", "site.json"), encoding="utf-8") as f:
            return json.load(f), ""
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def o(n, *f, y=""):
    return dict(n=n, y=y, st="doc", f=list(f))


HOLICE = {"lat": 50.0, "lon": 16.0, "re": "Holic"}
P = {1: o("Karel Novák", "* 1900 Lhota; kmotr Josef Malý z Holic", y="1900"),
     2: o("Jan Novák", "× 1905 Holice, Marie Hrubá", "† 1950 Holice", y="1870–1950"),
     3: o("Anna Malá", "* 1875 Lhota", y="1875")}
site, chyba = export(P, {"Holice": HOLICE})
if site is None:
    ma("export doběhne", False, chyba)
else:
    rodina = next(iter(site["families"].values()) if isinstance(site["families"], dict) else site["families"])
    ma("bez „nesezdán“: rodina vezme jediný sňatek otce", rodina["marriage"] == ["× 1905 Holice, Marie Hrubá"], rodina)
    obec = next(p for p in site["places"] if p["name"] == "Holice")
    osa = {t["slug"] for t in obec["timeline"]}
    ma("kmotr z Holic není na časové ose Holic", not any(s.startswith("karel-novak") for s in osa), osa)
    ma("vlastní úmrtí v Holicích na časové ose je", any(s.startswith("jan-novak") for s in osa), osa)
    ma("stránka obce bez pole „stranka“ = název obce", obec["page"] == "holice", obec["page"])

P[2] = o("Jan Novák", "nesezdán, Anna Malá", "× 1905 Holice, Marie Hrubá", "† 1950 Holice", y="1870–1950")
site, chyba = export(P, {"Holice": dict(HOLICE, stranka="holice-v-dejinach")})
if site is None:
    ma("export doběhne (nesezdán)", False, chyba)
else:
    rodina = next(iter(site["families"].values()) if isinstance(site["families"], dict) else site["families"])
    ma("„nesezdán“ má přednost před cizím sňatkem", rodina["marriage"] == ["nesezdán, Anna Malá"], rodina)
    obec = next(p for p in site["places"] if p["name"] == "Holice")
    ma("pole „stranka“ určí stránku obce", obec["page"] == "holice-v-dejinach", obec["page"])

# soubory stránek: chybějící originál se ohlásí, i když ve web/public/ zůstala stará kopie
tmp = tempfile.mkdtemp(prefix="soubory_test_")
try:
    shutil.copytree(os.path.join(SKILL, "template", "data"), os.path.join(tmp, "data"))
    shutil.copytree(TOOLS, os.path.join(tmp, "tools"), ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(os.path.join(SKILL, "template", "web"), os.path.join(tmp, "web"),
                    ignore=shutil.ignore_patterns("node_modules", "dist", ".astro"))
    with open(os.path.join(tmp, "data", "osoby.py"), "w", encoding="utf-8") as f:
        f.write(f"P = {P!r}\nLINES = {{}}\nSIDE = []\nISSUES = []\nHYPOTEZY = []\nSAME = {{}}\n")
    os.makedirs(os.path.join(tmp, "data", "stranky"), exist_ok=True)
    with open(os.path.join(tmp, "data", "stranky", "holice.md"), "w", encoding="utf-8") as f:
        f.write("---\ntitle: Holice\nlead: ''\n---\n![Ves](/stranky/holice/je.jpg)\n![Náves](/stranky/holice/n%C3%A1ves.jpg)\n"
                '<a href="/stranky/holice/neni.jpg"><img src="/stranky/holice/neni.jpg"></a>\n![Fara](/stranky/holice/kopie.jpg)\n')
    for cesta in (("dokumenty", "stranky", "holice", "je.jpg"), ("dokumenty", "stranky", "holice", "náves.jpg"),
                  ("web", "public", "stranky", "holice", "kopie.jpg")):
        soubor = os.path.join(tmp, *cesta)
        os.makedirs(os.path.dirname(soubor), exist_ok=True)
        open(soubor, "wb").close()
    r = subprocess.run(PY + [os.path.join(tmp, "tools", "export_web.py")], capture_output=True, text=True,
                       encoding="utf-8", cwd=os.path.join(tmp, "web"))
    hlasky = [x for x in r.stdout.splitlines() if "chybí soubor" in x]
    ma("chybějící soubor stránky se ohlásí jednou", sum("holice/neni.jpg" in x for x in hlasky) == 1, r.stdout + r.stderr)
    ma("stará kopie ve web/public/ chybějící originál nezakryje", sum("holice/kopie.jpg" in x for x in hlasky) == 1, hlasky)
    ma("existující soubory (i s diakritikou v adrese) bez hlášky", len(hlasky) == 2, hlasky)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

# stránky domů (tools/grunty.py)
import grunty  # noqa: E402
STRANKA = ("---\ntitle: Grunt Holice čp. 5\n---\n<!-- dum: Holic | 5, 7 -->\n"
           '<img loading="lazy" src="/stranky/holice-cp5/skica.jpg">\n\nText.\n\n## Prameny\n- kniha\n')
ZAP = [dict(klic=k, datum=d, nazev=n, shrnuti=s) for k, d, n, s in (
    ("c", "3. 2. 1850", "Křest Jana", "V Holicích (čp. 5) se narodil Jan."),
    ("a", "asi 1783", "Soupis: Novákovi v Holicích v domě čp. 7", ""),
    ("b", "23. 10. 1849", "Prodej", "Grunt Holice čp. 5 koupil Karel."),
    ("x", "1800", "Křest", "Narozen v Holicích čp. 50."),
    ("y", "1801", "Křest", "Narozen ve Lhotě čp. 5, kmotr z Holic."))]
ma("dům: zápisy podle data, čp. 50 ani jiná ves ne", [z["klic"] for z in grunty.records(STRANKA, ZAP)] == ["a", "b", "c"],
   grunty.records(STRANKA, ZAP))
s = grunty.with_records(STRANKA, ZAP)
ma("dům: tabulka před Prameny", s.index("| 23. 10. 1849 | [Prodej](/zdroj/b/) |") < s.index("## Prameny"), s)
ma("stránka bez značky beze změny", grunty.with_records("## Prameny\n", ZAP) == "## Prameny\n")
ma("rozcestník: počet, obrázek a rod", grunty.overview({"holice-cp5": STRANKA, "holice": "text"}, ZAP, {"novakovi": [["/stranka/holice-cp5/", "Grunt"]]})
   == {"holice-cp5": dict(zapisu=3, obrazek="/stranky/holice-cp5/skica.jpg", rod="novakovi")})
LIDI, ODKAZY = {4: o("Jan Novák", y="1850")}, {"4": [["/stranka/holice-cp5/", "Grunt"]]}
h = grunty.otisk("holice-cp5", STRANKA, LIDI, ZAP, ODKAZY)
ma("otisk se změní s novým zápisem o domě i s údaji osoby, cizím zápisem ne",
   h != grunty.otisk("holice-cp5", STRANKA, LIDI, ZAP[:2], ODKAZY)
   and h != grunty.otisk("holice-cp5", STRANKA, {4: o("Jan Novák", y="1851")}, ZAP, ODKAZY)
   and h == grunty.otisk("holice-cp5", STRANKA, LIDI, ZAP[:3], ODKAZY))

# stálé adresy osob (data/adresy.json)
tmp = tempfile.mkdtemp(prefix="adresy_test_")
puvodni_data = export_web.DATA
try:
    export_web.DATA = tmp
    A = {4: o("Anna Malá"), 6: o("Jan Novák", y="1801")}
    s1 = export_web.stable_slugs(A, {})
    ulozeno = json.load(open(os.path.join(tmp, "adresy.json"), encoding="utf-8"))
    ma("první běh: adresy jako dřív a uložené", s1 == {4: "anna-mala", 6: "jan-novak-1801"}
       and ulozeno == {"4": "anna-mala", "6": "jan-novak-1801"}, (s1, ulozeno))
    A[2] = o("Anna Malá")
    A[6] = o("Jan Novák", y="1801–1860")
    A[3] = o("Jan Novák", y="1801")
    s2 = export_web.stable_slugs(A, {})
    ma("jmenovec s nižším číslem nepřebere adresu", s2[4] == "anna-mala" and s2[2] == "anna-mala-2", s2)
    ma("stejné jméno i rok: nová osoba dostane -číslo", s2[6] == "jan-novak-1801" and s2[3] == "jan-novak-1801-3", s2)
    del A[4]
    A[5] = o("Anna Malá")
    s3 = export_web.stable_slugs(A, {})
    ma("adresa smazané osoby zůstane rezervovaná", s3[5] == "anna-mala-5" and 4 not in s3, s3)
    s4 = export_web.stable_slugs(A, {5: 2})
    ma("alias SAME nedostane vlastní adresu", 5 not in s4 and s4[2] == "anna-mala-2", s4)
finally:
    export_web.DATA = puvodni_data
    shutil.rmtree(tmp, ignore_errors=True)

print(f"\n{sum(VYSLEDKY)} z {len(VYSLEDKY)} v pořádku")
sys.exit(0 if all(VYSLEDKY) else 1)
