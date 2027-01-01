#!/usr/bin/env python3
"""Body do mapa-matrik z hotového čtení: snímek, druh, rok, měsíce, případně ves. Bez jmen. Nic neodesílá.

  do_mapy.py <konečné.tsv> <data/…/kniha.json> --kdo <účet GitHubu> [--oddily "Ves:1L-20R,35L-40R;Jiná:21L-34R"] [--zapis]

--oddily u knihy dělené po vsích: ves se bere podle místa v knize, ne podle obce v zápisu. Cizí body se nemění ani nemažou;
liší-li se měsíce, jen se vypíšou. Bez --zapis ukáže, co by přibylo.
"""
import argparse, collections, csv, datetime, json, re, sys
from pathlib import Path

RIM = " I II III IV V VI VII VIII IX X XI XII".split(" ")


def misto(s):
    m = re.fullmatch(r"(\d+)([LR]?)", s.strip())
    if not m:
        sys.exit(f"nerozumím místu {s!r}")
    return int(m[1]) * 2 + (m[2] == "R")


def mesice(m):
    m = {x for x in m if x}
    return "" if not m else RIM[min(m)] + (f"–{RIM[max(m)]}" if len(m) > 1 else "")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cteni")
    ap.add_argument("mapa")
    ap.add_argument("--kdo", required=True)
    ap.add_argument("--oddily", default="")
    ap.add_argument("--zapis", action="store_true")
    a = ap.parse_args()
    raw = Path(a.mapa).read_text(encoding="utf-8")
    d = json.loads(raw)
    oddily = []
    for cast in filter(None, a.oddily.split(";")):
        ves, useky = cast.rsplit(":", 1)
        for u in useky.split(","):
            od, do = u.split("-")
            oddily.append((ves.strip(), misto(od), misto(do)))
    nove = collections.defaultdict(list)
    with open(a.cteni, encoding="utf-8", newline="") as h:
        for r in csv.DictReader(h, delimiter="\t", quoting=csv.QUOTE_NONE):
            m = re.match(r"~?(\d{4})(?:-(\d\d))?", r["datum"])
            if r["typ"] not in ("N", "O", "Z") or not m:
                continue
            p = misto(r["snimek"])
            vsi = [v for v, od, do in oddily if od <= p <= do]
            if oddily and len(vsi) != 1:
                sys.exit(f"{r['snimek']}: patří do {len(vsi)} oddílů, oprav --oddily")
            nove[p // 2, r["typ"], int(m[1]), vsi[0] if vsi else None].append(int(m[2] or 0))
    stare = {(p["scan"], p.get("type"), p.get("year"), p.get("place")): p for p in d["points"]}
    if not oddily and any(p.get("place") and p.get("type") in ("N", "O", "Z") for p in d["points"]):
        sys.exit("mapa má body po vsích, zadej --oddily (jinak by se body zdvojily)")
    pred = len(d["points"])
    for k in sorted(nove, key=lambda k: (k[0], k[1], k[2], k[3] or "")):
        m = mesice(nove[k])
        if k not in stare:
            b = {"scan": k[0], "type": k[1], "year": k[2], **({"months": m} if m else {}), **({"place": k[3]} if k[3] else {}), "by": a.kdo}
            d["points"].append(b)
            print("nový:", json.dumps(b, ensure_ascii=False))
        elif m and stare[k].get("months") != m:
            if stare[k].get("by") == a.kdo:
                print("upraven:", k, stare[k].get("months"), "→", m)
                stare[k]["months"] = m
            else:
                print("cizí bod má jiné měsíce, neměním:", k, stare[k].get("months"), "×", m)
    print("v mapě navíc proti čtení:", [k for k in stare if k not in nove and k[1] in ("N", "O", "Z")])
    print(f"bodů {pred} → {len(d['points'])}")
    if a.zapis:
        d["points"].sort(key=lambda p: p["scan"])
        d.setdefault("sources", []).append({"by": a.kdo, "date": datetime.date.today().isoformat()})
        odsazeni = re.search(r"\n( +)\"", raw)
        Path(a.mapa).write_text(json.dumps(d, ensure_ascii=False, indent=len(odsazeni[1]) if odsazeni else 2)
                                + ("\n" if raw.endswith("\n") else ""), encoding="utf-8", newline="\n")
        print("zapsáno")


main()
