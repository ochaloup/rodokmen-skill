#!/usr/bin/env python3
"""Spotřeba tokenů pomocníků podle kroků, z přepisů Claude Code na disku. Bez dotazu na uživatele a bez sítě.

  spotreba.py <text v zadání, např. název složky knihy> [--od RRRR-MM-DD]

Krok se pozná podle souboru zadání (zadani_<krok>.md). Hlavní sezení a Codex v součtu nejsou. Podíl je odhad: váhy
tokenů (výstup 5, zápis do mezipaměti 2, čtení z ní 0,1) vůči vstupu; přepočet na procenta limitu není známý.
"""
import argparse, collections, json, os, re, sys
from pathlib import Path

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("text")
ap.add_argument("--od", default="")
a = ap.parse_args()
koren = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
soucty = collections.defaultdict(lambda: [0] * 5)
for f in koren.glob("*/*/subagents/**/*.jsonl"):
    zadani, usage, model = None, {}, "?"
    with open(f, encoding="utf-8", errors="ignore") as h:
        for radek in h:
            try:
                d = json.loads(radek)
            except ValueError:
                continue
            m = d.get("message") or {}
            if zadani is None and d.get("type") == "user":
                zadani = json.dumps(m.get("content"), ensure_ascii=False)
                if a.text not in zadani or d.get("timestamp", "") < a.od:
                    break
            if m.get("usage"):
                usage[m.get("id")] = m["usage"]
                model = m.get("model") or model
    if not usage:
        continue
    k = re.search(r"zadani_(\w+)\.md", zadani or "")
    s = soucty[k[1] if k else "ostatní", model]
    s[0] += 1
    for u in usage.values():
        for i, klic in enumerate(("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"), 1):
            s[i] += u.get(klic) or 0
if not soucty:
    sys.exit("žádný přepis pomocníka s tímto textem; spotřebu vynech a pokračuj")
vaha = {k: s[1] + 5 * s[2] + 2 * s[3] + .1 * s[4] for k, s in soucty.items()}
print("krok\tmodel\tpomocníků\tvýstup mil.\tzápis mil.\tčtení mil.\tpodíl")
for k in sorted(soucty, key=lambda k: -vaha[k]):
    s = soucty[k]
    print(*k, s[0], *(f"{x / 1e6:.2f}" for x in s[2:]), f"{vaha[k] / sum(vaha.values()):.0%}", sep="\t")
