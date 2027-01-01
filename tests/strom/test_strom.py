"""Data pro záložku Strom a pohled „V čase“ (tools/strom_cas.py): čtení let, vazby příbuzných a kontrola rozporů.

Spuštění z kořene repozitáře: python3 -I tests/strom/test_strom.py skills/rodokmen/tools
"""
import os, sys

sys.path.insert(0, os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "skills/rodokmen/tools"))
import strom_cas as sc

vysledky = []


def over(co, je, ma):
    vysledky.append(je == ma)
    print(f"[{'OK ' if je == ma else 'CHYBA'}] {co}" + ("" if je == ma else f": {je!r}, čekal jsem {ma!r}"))


def datum(t):
    return sc._clean(sc.parse_date(t))


over("celé datum", datum("17. 10. 1828 Holice"), dict(y=1828, m=10, d=17))
over("asi", datum("asi 1799"), dict(y=1799, q="asi"))
over("číslo domu není rok", datum("bydlel v čp. 1650"), None)
over("rozmezí", datum("1781–1783"), dict(y=1781, y2=1783, q="mezi"))
over("fakt o jiném člověku", sc.fact_event("1. manžel Jan († před 1864)"), None)
over("křest dcery není narození", (sc.fact_event("křest dcery Anny 22. 2. 1795") or "-")[0], "f")
for y, ma in (("1746–1825", (dict(y=1746), dict(y=1825), None)),
              ("– po 1921", (None, None, dict(y=1921, q="po"))),
              ("doložena 1713–1728", (None, None, dict(y=1713, y2=1728))),
              ("zmíněn 1651", (None, None, dict(y=1651))),
              ("doložen 1750–1763, † před 1/1789", (None, dict(y=1789, m=1, q="před"), dict(y=1750, y2=1763))),
              ("doložena 1683 – † 1729", (None, dict(y=1729), dict(y=1683))),
              ("* 1721, doložen do 1782", (dict(y=1721), None, dict(y=1782))),
              ("* asi 1652–1657", (dict(y=1652, y2=1657, q="asi"), None, None)),
              ("1680 – před 1740", (dict(y=1680), dict(y=1740, q="před"), None)),
              ("† 1940", (None, dict(y=1940), None))):
    over(f"roky „{y}“", sc.parse_years(y), ma)

P = {1: dict(n="Jan Novák", y="1900–1970", st="doc", sex="M", f=[]),
     2: dict(n="Josef Novák", y="1870–1930", st="doc", f=["† 3. 2. 1930 Holice", "† před 1935"]),
     3: dict(n="Anna Malá", y="1875–1940", st="doc", f=[]),
     4: dict(n="Petr Novák", y="doložen 1865–1880", st="prob", f=["* 1. 1. 1840 dům postavil jeho děd"])}


def strom(side, P=P):
    slugs = {k: str(k) for k in P}
    people = {str(k): dict(k=k, name=p["n"], y=p["y"], st=p["st"], sex=p.get("sex", "F" if k % 2 else "M"), rel="", lineSlug="", facts=p["f"],
                           note="", records=[], father=str(2 * k) if 2 * k in P else None, mother=str(2 * k + 1) if 2 * k + 1 in P else None,
                           spouse=str(k ^ 1) if k > 1 and k ^ 1 in P else None) for k, p in P.items()}
    return {n["n"]: n for n in sc.tree_data(P, side, slugs, people, {}, lambda t: t.lower().replace(" ", "-"))["nodes"]}


def b(**k):
    return dict(dict(k=1, t="Text.", vztah="sourozenec", r=[]), **k)


u = strom([b(n="Bratr"), b(n="Po Otci", polo="otec"), b(n="Po Matce", polo="matka"), b(n="Neurčený", polo=True), b(k=2, n="Dcera", vztah="dite", sex="F"),
           b(k=2, n="Dcera Jiná", vztah="dite", polo=True, sex="F"), b(k=2, n="Druhá Žena", vztah="manzel", sex="F"), dict(k=2, n="Bez vztahu")])
over("sourozenec má oba rodiče", u["Bratr"]["p"], ["2", "3"])
over("nevlastní po otci má jen otce", u["Po Otci"]["p"], ["2"])
over("nevlastní po matce má jen matku", u["Po Matce"]["p"], ["3"])
over("nevlastní bez určení nemá rodiče, jen sourozence", (u["Neurčený"].get("p"), u["Neurčený"]["sib"]), (None, "1"))
over("dítě předka má oba rodiče", u["Dcera"]["p"], ["2", "3"])
over("dítě z jiného vztahu jen předka", u["Dcera Jiná"]["p"], ["2"])
over("další manželka je u předka", u["Josef Novák"]["sp"], ["3", "druhá-žena"])
over("příbuzný bez vztahu ve stromu není", "Bez vztahu" in u, False)


def hlasi(side, P=P):
    return len(sc.kontrola(P, side, {}, []))


over("kontrola: správná data projdou", hlasi([b(n="Marie", y="1898–1960", sex="F")]), 0)
over("kontrola: rok dítěte v textu se nebere jako narození", hlasi([b(n="Marie", sex="F", t="Dcera Rozálie * 2. 3. 1802.")]), 0)
over("kontrola: otec mladší než dítě", hlasi([b(n="Marie", y="* 1872", polo="otec")]), 1)
over("kontrola: narození po smrti matky", hlasi([b(n="Marie", y="* 1941", polo="matka")]), 2)
over("kontrola: úmrtí před narozením", hlasi([b(k=4, n="Marie", y="1900–1890", vztah="pribuzny")]), 1)
over("kontrola: pole y proti faktu předka", hlasi([], {**P, 3: dict(P[3], f=["† 5. 5. 1950 Holice"])}), 1)
over("kontrola: prověřený případ se nehlásí", hlasi([b(n="Marie", y="* 1872", polo="otec", overeno={"cas": "ověřeno v matrice"})]), 0)
H = dict(id="x", od=1866, nazev="Válka", zdroj="https://example.org", druh="valka", oblast="cz")
over("dějiny: správná událost", sc.kontrola_historie({"udalosti": [H]}, {}), [])
over("dějiny: konec před začátkem a neznámá obec", len(sc.kontrola_historie({"udalosti": [{**H, "do": 1860, "mista": ["Nikde"]}]}, {})), 2)
print(f"\n{sum(vysledky)} z {len(vysledky)} v pořádku")
sys.exit(0 if all(vysledky) else 1)
