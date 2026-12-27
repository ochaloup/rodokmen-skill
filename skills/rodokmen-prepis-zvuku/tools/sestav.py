"""Zkontroluje redakci proti automatickým průchodům a složí z ní výsledný přepis v Markdownu.

Redakce je prostý text:
    ## 00:01:23 Téma úseku
    A: Věta. [nejisté?] [nesrozumitelné]
    B: Odpověď.
"""
import argparse
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from spolecne import cas, nacti, sekundy, slova, uloz

NADPIS = re.compile(r"^## (\d\d:\d\d:\d\d) (.+)$")
REPLIKA = re.compile(r"^([A-Z]\??|\*): (.+)$")


def cti(cesta):
    bloky = []
    for n, radek in enumerate(cesta.read_text(encoding="utf-8").splitlines(), 1):
        if not radek.strip():
            continue
        if m := NADPIS.match(radek):
            bloky.append(dict(od=sekundy(m[1]), tema=m[2].strip(), repliky=[]))
        elif (m := REPLIKA.match(radek)) and bloky:
            bloky[-1]["repliky"].append([m[1], m[2].strip()])
        else:
            raise SystemExit(f"{cesta}:{n}: nerozumím řádku: {radek[:80]}")
    return bloky


def nahrazka(slovnik):
    if not slovnik:
        return lambda w: True
    from spylls.hunspell import Dictionary
    return Dictionary.from_files(str(slovnik)).lookup


def main():
    p = argparse.ArgumentParser()
    p.add_argument("redakce", type=Path)
    p.add_argument("metadata", type=Path, help="metadata.json sady nahrávek")
    p.add_argument("klic", help="klíč nahrávky v metadatech")
    p.add_argument("vystup", type=Path, help="složka pro <klíč>.md a <klíč>.kontrola.json")
    p.add_argument("--pruchody", type=Path, nargs="+", required=True)
    p.add_argument("--slovnik", type=Path, help="cs_CZ bez přípony (hunspell)")
    p.add_argument("--povolena", type=Path, help="slova, která slovník nezná a jsou správně, jedno na řádek")
    a = p.parse_args()
    meta = nacti(a.metadata)
    n = meta["nahravky"][a.klic]
    bloky = cti(a.redakce)
    delka = n["delka_s"]
    chyby = []
    for x, y in zip(bloky, bloky[1:] + [dict(od=delka)]):
        x["do"] = y["od"]
        if not 0 <= x["od"] < x["do"] <= delka:
            chyby.append(f"časy nejdou po sobě: {cas(x['od'])}")
    mluvci = {h.rstrip("?") for b in bloky for h, _ in b["repliky"]} - {"*"}
    chyby += [f"mluvčí {h} není v metadatech" for h in sorted(mluvci - set(meta["mluvci"]))]

    pruchody = [nacti(x)["segmenty"] for x in a.pruchody]
    casovana = [[(w[0], s) for seg in pr for w in seg["slova"] for s in slova(w[2])] for pr in pruchody]
    je_slovo = nahrazka(a.slovnik)
    povolena = set(a.povolena.read_text(encoding="utf-8").lower().split()) if a.povolena else set()
    bez_opory, neznama, cisla, vynechano = [], Counter(), [], []
    celkem = opreno = 0
    for b in bloky:
        okoli = {s for pr in casovana for t, s in pr if b["od"] - 6 <= t <= b["do"] + 6}
        text = " ".join(t for h, t in b["repliky"] if h != "*")
        moje = slova(text)
        celkem += len(moje)
        chybi = [s for s in moje if s not in okoli]
        opreno += len(moje) - len(chybi)
        if chybi:
            bez_opory.append(dict(cas=cas(b["od"]), slova=sorted(set(chybi))))
        cisla += [dict(cas=cas(b["od"]), cislo=s) for s in set(chybi) if s.isdigit()]
        for w in set(re.findall(r"[^\W\d_]+", re.sub(r"\[[^\]]*\]", " ", text))):
            if w.lower() not in povolena and not (je_slovo(w) or je_slovo(w.lower())):
                neznama[w] += 1
        # slova, na kterých se shodly aspoň dva průchody, by v redakci neměla mizet ve velkém
        useky = [{s for t, s in pr if b["od"] <= t < b["do"] and len(s) > 3} for pr in casovana]
        shoda = {s for i, u in enumerate(useky) for s in u if sum(s in v for v in useky) >= 2}
        vse = set(moje) | set(slova(" ".join(t for h, t in b["repliky"] if h == "*").replace("[", " ").replace("]", " ")))
        ztraceno = sorted(shoda - vse)
        if len(shoda) >= 8 and len(ztraceno) / len(shoda) > 0.35:
            vynechano.append(dict(cas=cas(b["od"]), podil=round(len(ztraceno) / len(shoda), 2), slova=ztraceno))
    nejista = [dict(cas=cas(b["od"]), text=m) for b in bloky for h, t in b["repliky"] if h != "*" for m in re.findall(r"\[[^\]]*\]", t)]

    zprava = dict(chyby=chyby, slov=celkem, podil_slov_v_nekterem_pruchodu=round(opreno / max(1, celkem), 3),
                  slova_bez_opory=bez_opory, cisla_bez_opory=cisla, neznama_slova=dict(neznama), mozna_vynechano=vynechano,
                  nejista_mista=nejista, overeno_poslechem=False)
    uloz(a.vystup / f"{a.klic}.kontrola.json", zprava)
    print(f"{a.klic}: slov {celkem}, v některém průchodu {opreno / max(1, celkem):.0%}, nejistých míst {len(nejista)}, "
          f"neznámých slov {len(neznama)}, možná vynechaných úseků {len(vynechano)}")
    if chyby:
        raise SystemExit("CHYBY: " + "; ".join(chyby))

    ven = [f"# {n['nazev']}", "", f"- **Kdy:** {n['kdy']}, délka {cas(delka)}", f"- **Kde a za jakých okolností:** {n['okolnosti']}",
           f"- **Zvuk:** `{n['soubor']}`, SHA-256 `{n['sha256']}`", "- **Mluvčí:**"]
    casy = Counter()
    for b in bloky:
        for h, t in b["repliky"]:
            casy[h.rstrip("?")] += len(slova(t))
    ven += [f"  - **{h}** – {meta['mluvci'][h]}" for h in sorted(mluvci)]
    ven += ["", meta["poznamka"], "", "## Témata", ""]
    for b in bloky:
        podil = Counter()
        for h, t in b["repliky"]:
            if h != "*":
                podil[h.rstrip("?")] += len(slova(t))
        kdo = ", ".join(f"{h} {s / sum(podil.values()):.0%}".replace("%", " %") for h, s in podil.most_common())
        ven.append(f"- {cas(b['od'])} {b['tema']}" + (f" – {kdo}" if kdo else ""))
    ven += ["", "## Přepis", ""]
    for b in bloky:
        ven += [f"### {cas(b['od'])} {b['tema']}", ""]
        for h, t in b["repliky"]:
            ven += [f"*({t})*" if h == "*" else f"**{h}:** {t}", ""]
    (a.vystup / f"{a.klic}.md").write_text("\n".join(ven).rstrip() + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
