"""Použití: python3 -I pauzy.py <nahravka.wav> <pauzy.js> <vystup.wav> – vloží ticho podle PAUZY = [[čas, délka], …]."""
import json
import re
import subprocess
import sys

vstup, pauzy_js, vystup = sys.argv[1:4]
pauzy = sorted(json.loads(re.search(r"PAUZY\s*=\s*(\[.*?\]);", open(pauzy_js).read(), re.S).group(1)))
filtry, vstupy, od = [], [], 0.0
for i, (t, d) in enumerate(pauzy):
    filtry.append(f"[0:a]atrim={od}:{t},asetpts=N/SR/TB[a{i}];anullsrc=r=24000:cl=mono,atrim=0:{d}[s{i}]")
    vstupy += [f"[a{i}]", f"[s{i}]"]
    od = t
filtry.append(f"[0:a]atrim={od},asetpts=N/SR/TB[z]")
vstupy.append("[z]")
graf = ";".join(filtry) + ";" + "".join(vstupy) + f"concat=n={len(vstupy)}:v=0:a=1[o]"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vstup, "-filter_complex", graf, "-map", "[o]", vystup], check=True)
print(f"{vystup}: vloženo {len(pauzy)} pauz, {sum(d for _, d in pauzy):.1f} s")
