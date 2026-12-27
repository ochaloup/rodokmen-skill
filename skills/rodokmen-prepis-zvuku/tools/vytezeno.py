"""Ověří, že každé téma přepisu má v tabulce vytěžení aspoň jeden úplný řádek."""
import argparse
import re
from pathlib import Path

VYSLEDKY = ("potvrzuje", "doplňuje", "odporuje", "vynecháno")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("tabulka", type=Path, help="VYTEZENI.md")
    p.add_argument("prepisy", type=Path, nargs="+", help="hotové přepisy <klíč>.md")
    a = p.parse_args()
    radky, klic, chyby = {}, None, []
    for r in a.tabulka.read_text(encoding="utf-8").splitlines():
        if r.startswith("## "):
            klic = r[3:].strip()
        elif re.match(r"\| *\d\d:\d\d:\d\d", r):
            bunky = [b.strip() for b in r.strip().strip("|").split("|")]
            if len(bunky) != 4 or not all(bunky):
                chyby.append(f"{klic} {bunky[0]}: řádek nemá 4 vyplněné sloupce")
            elif not bunky[3].startswith(VYSLEDKY):
                chyby.append(f"{klic} {bunky[0]}: výsledek musí začínat slovem {' / '.join(VYSLEDKY)}")
            radky.setdefault(klic, set()).add(bunky[0])
    temat = 0
    for f in a.prepisy:
        temata = re.findall(r"^### (\d\d:\d\d:\d\d) (.+)$", f.read_text(encoding="utf-8"), re.M)
        temat += len(temata)
        if not temata:
            chyby.append(f"{f.stem}: v přepisu není žádné téma")
        moje = radky.get(f.stem, set())
        chyby += [f"{f.stem} {c}: chybí téma „{t}“" for c, t in temata if c not in moje]
        chyby += [f"{f.stem} {c}: takové téma v přepisu není" for c in sorted(moje - {c for c, _ in temata})]
    print(f"témat {temat}, chyb {len(chyby)}")
    if chyby:
        raise SystemExit("\n".join(chyby))


if __name__ == "__main__":
    main()
