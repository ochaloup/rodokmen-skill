"""Test kontroly „nezaložení rodiče“ (tools/kontrola.py): údaj nebo vlastní zápis jmenuje rodiče, který ve stromu chybí.

Z kořene repozitáře:
  python3 -I tests/kontrola/test_rodice.py skills/rodokmen/tools/kontrola.py
"""
import importlib.util, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[1])))
spec = importlib.util.spec_from_file_location("kontrola", os.path.abspath(sys.argv[1]))
k = importlib.util.module_from_spec(spec)
spec.loader.exec_module(k)
V = []
JMENA = [dict(n=n) for n in ("Jan Malý", "Josef Malý", "Matěj Malý", "Jiří Malý", "Marek Malý", "Pavel Malý", "Anna Malá",
                             "Marie Malá", "Barbora Malá", "Dorota Malá")]   # jména, podle kterých se pozná 2. pád


def neznamy(p):
    return p.get("n", "").startswith(("otec neuveden", "matka neuvedena"))


def check(nazev, cekam, cislo=2, jmeno="Jan Novák", f=(), klic=None, text="", dalsi=None, same=None, **osoba):
    P = {cislo: dict(n=jmeno, f=list(f), r=[klic] if klic else [], **osoba), **(dalsi or {})}
    zaz = [dict(klic=klic, shrnuti=text)] if klic else []
    out = [(c, kdo, jm) for c, kdo, jm, *_ in k.nezalozeni_rodice(P, JMENA, same or {}, zaz, neznamy)]
    V.append(out == [(cislo, *x) for x in cekam])
    print(("OK   " if V[-1] else "CHYBA ") + nazev + ("" if V[-1] else f"  {out}"))


KREST, SNATEK = "lhota_krest_jan_novak_1771", "lhota_snatek_jan_novak_anna_mala_1795"
OBA = "Jan, syn sedláka Josefa Nováka a jeho ženy Anny."
check("vlastní křest jmenuje oba", [("otec", "Josefa"), ("matka", "Anny")], klic=KREST, text=OBA)
check("otec už ve stromu je", [("matka", "Anny")], klic=KREST, text=OBA, dalsi={4: dict(n="Josef Novák")})
check("oba ve stromu", [], klic=KREST, text=OBA, dalsi={4: dict(n="Josef Novák"), 5: dict(n="Anna")})
check("„otec neuveden“ nestačí", [("otec", "Josefa")], klic=KREST, text=OBA, dalsi={4: dict(n="otec neuveden"), 5: dict(n="Anna")})
check("druhé místo ve stromu (SAME)", [], klic=KREST, text=OBA, same={8: 2}, dalsi={16: dict(n="Josef Novák"), 17: dict(n="Anna")})
check("údaj osoby", [("otec", "Matěje")], cislo=3, jmeno="Anna Malá", f=["dcera Matěje Malého z Lhoty"])
check("údaj o dítěti v 1. pádě", [], cislo=3, jmeno="Anna Malá", f=["dcera Marie * 1790", "syn Josef * 1792"])
check("dcera u muže je dítě", [], f=["dcera Matěje"])
check("svatba: ženich", [("otec", "Jiřího")], klic=SNATEK, text="Jan Novák, syn † Jiřího Nováka, a Anna, dcera Marka Malého.")
check("svatba: nevěsta", [("otec", "Marka")], cislo=3, jmeno="Anna Malá", klic=SNATEK,
      text="Jan Novák, syn † Jiřího Nováka, a Anna, dcera Marka Malého.")
check("křest dítěte stejného jména cituje i manželka", [], klic=KREST, text="Jan, syn Jana Nováka a Doroty.",
      dalsi={3: dict(n="Dorota", r=[KREST])})
check("úmrtí syna stejného jména", [], klic="lhota_umrti_jan_novak_1790", text="Jan, syn Jana Nováka, 4 roky.")
check("zápis jmenovce s jiným příjmením", [], klic="lhota_krest_jan_dvorak_1771", text="Jan, syn Josefa Dvořáka.")
check("odškrtnuto v overeno", [], klic=KREST, text=OBA, overeno={"nezalozeni-rodice": "jen kandidát křtu"})
print(f"\n{sum(V)} z {len(V)} správně")
sys.exit(0 if all(V) else 1)
