#!/usr/bin/env python3
"""Hlídka nových fotek pro skill rodokmen-badatelna.

  hlidka.py hlidej <složka> [--vse]   vypíše řádek za každou novou (dosynchronizovanou) fotku
  hlidka.py hotovo <složka> <foto>…   označí fotky jako zpracované
  hlidka.py stav <složka>             kolik fotek je hotových a kolik čeká
  hlidka.py vyrez <foto> x0,y0,x1,y1  výřez z originálu (zlomky 0–1) do pracovni/badatelna/vyrezy/
  hlidka.py ted <složka> "řádek" …     celý TED.md přepíše zadanými řádky

Stav je v pracovni/badatelna/<název složky>/ (spouštět z kořene projektu).
"""
import os
import subprocess
import sys
import time
from pathlib import Path

PRIPONY = {".jpg", ".jpeg", ".png", ".heic", ".webp", ".tif", ".tiff"}
INTERVAL = 2


def slozka_stavu(sledovana: Path) -> Path:
    s = Path("pracovni/badatelna") / sledovana.name
    (s / "nahledy").mkdir(parents=True, exist_ok=True)
    (s / "prepisy").mkdir(exist_ok=True)
    return s


def vyres(cesta: str) -> Path:
    for p in (Path(cesta), Path("pracovni") / cesta):
        if p.is_dir():
            return p.resolve()
    sys.exit(f"složka nenalezena: {cesta}")


def fotky(sledovana: Path):
    for p in sorted(sledovana.rglob("*")):
        rel = p.relative_to(sledovana)
        if any(c.startswith((".", "~")) for c in rel.parts):
            continue
        if p.suffix.lower() in PRIPONY and p.is_file():
            yield p


def nacti_hotove(stav: Path) -> set:
    f = stav / "zpracovane.txt"
    return set(f.read_text().split("\n")) - {""} if f.exists() else set()


def pridej_hotove(stav: Path, rel: list):
    with open(stav / "zpracovane.txt", "a") as f:
        f.writelines(r + "\n" for r in rel)


def nahled(foto: Path, stav: Path, rel: str) -> Path:
    cil = stav / "nahledy" / (rel.replace("/", "__").rsplit(".", 1)[0] + ".jpg")
    if not cil.exists():
        subprocess.run(["magick", str(foto), "-auto-orient", "-resize", "1600x1600>",
                        "-quality", "85", str(cil)], check=False, capture_output=True)
    return cil


def hlidej(sledovana: Path, vse: bool):
    stav = slozka_stavu(sledovana)
    if not (stav / "zpracovane.txt").exists():
        existujici = [] if vse else [str(p.relative_to(sledovana)) for p in fotky(sledovana)]
        pridej_hotove(stav, existujici)
        print(f"START {sledovana}: {len(existujici)} starších fotek bráno jako hotové", flush=True)
    hotove = nacti_hotove(stav)
    print(f"HLÍDÁM {sledovana} (hotových {len(hotove)}, stav {stav})", flush=True)
    posledni, ohlasene = {}, set()
    while True:
        for p in fotky(sledovana):
            rel = str(p.relative_to(sledovana))
            if rel in hotove or rel in ohlasene:
                continue
            st = p.stat()
            otisk = (st.st_size, st.st_mtime)
            if st.st_size > 0 and posledni.get(rel) == otisk:
                n = nahled(p, stav, rel)
                print(f"NOVÁ FOTKA {p} | náhled {n.resolve()}", flush=True)
                ohlasene.add(rel)
            posledni[rel] = otisk
        time.sleep(INTERVAL)


def vyrez(foto: Path, ramec: str):
    x0, y0, x1, y1 = (float(v) for v in ramec.split(","))
    stav = Path("pracovni/badatelna/vyrezy")
    stav.mkdir(parents=True, exist_ok=True)
    cil = stav / f"{foto.stem}_{ramec.replace(',', '-')}.jpg"
    subprocess.run(["magick", str(foto), "-auto-orient", "-set", "option:distort:viewport",
                    f"%[fx:{x1 - x0}*w]x%[fx:{y1 - y0}*h]+%[fx:{x0}*w]+%[fx:{y0}*h]",
                    "-filter", "point", "-distort", "SRT", "0", "+repage",
                    "-resize", "2400x2400>", str(cil)], check=True)
    print(cil.resolve())


def main():
    a = sys.argv[1:]
    if len(a) == 3 and a[0] == "vyrez":
        return vyrez(Path(a[1]), a[2])
    if len(a) >= 3 and a[0] == "ted":
        (slozka_stavu(vyres(a[1])) / "TED.md").write_text("\n".join(a[2:]) + "\n")
        return print("TED.md přepsán")
    if len(a) < 2 or a[0] not in ("hlidej", "hotovo", "stav"):
        sys.exit(__doc__)
    sledovana = vyres(a[1])
    stav = slozka_stavu(sledovana)
    if a[0] == "hlidej":
        hlidej(sledovana, "--vse" in a[2:])
    elif a[0] == "hotovo":
        rel = [str(Path(f).resolve().relative_to(sledovana)) for f in a[2:]]
        pridej_hotove(stav, rel)
        print(f"hotovo: {len(rel)}")
    else:
        hotove = nacti_hotove(stav)
        vsechny = [str(p.relative_to(sledovana)) for p in fotky(sledovana)]
        ceka = [r for r in vsechny if r not in hotove]
        print(f"{sledovana}: fotek {len(vsechny)}, hotových {len(vsechny) - len(ceka)}, čeká {len(ceka)}")
        for r in ceka:
            print("  čeká:", r)


if __name__ == "__main__":
    main()
