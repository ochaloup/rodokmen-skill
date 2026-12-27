"""Podklad pro redakci: všechny průchody vedle sebe po krátkých úsecích, s hlasy a s místy, kde se liší."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from spolecne import cas, nacti, sekundy


def main():
    p = argparse.ArgumentParser()
    p.add_argument("pruchody", type=Path, nargs="+")
    p.add_argument("--mluvci", type=Path)
    p.add_argument("--od", type=sekundy, default=0)
    p.add_argument("--do", type=sekundy, default=10 ** 9)
    p.add_argument("--usek", type=float, default=30)
    a = p.parse_args()
    data = {x.name.split(".", 1)[1].rsplit(".", 1)[0]: nacti(x)["segmenty"] for x in a.pruchody}
    hlasy = nacti(a.mluvci)["repliky"] if a.mluvci else []
    konec = min(a.do, max(s["do"] for v in data.values() for s in v))
    t = a.od
    while t < konec:
        print(f"\n### {cas(t)}")
        if hlasy:
            print("HLASY:", " / ".join(f"{h}{'' if jiste else '?'}: {text}" for od, _, h, jiste, _, _, text in hlasy if t <= od < t + a.usek))
        for jmeno, segmenty in data.items():
            kus = "".join(w[2] if w[3] >= 0.35 else f" ~{w[2].strip()}" for s in segmenty for w in s["slova"] if t <= w[0] < t + a.usek)
            print(f"{jmeno}: {kus.strip()}")
        t += a.usek


if __name__ == "__main__":
    main()
