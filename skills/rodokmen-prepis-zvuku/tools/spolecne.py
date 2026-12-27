"""Společné funkce pro přepis zvuku."""
import hashlib
import json
import re
import subprocess
from pathlib import Path

RATE = 16000
UPRAVY = {"puvodni": None, "vyrovnana": "highpass=f=80,dynaudnorm=f=150:g=15"}


def zvuk(cesta, uprava="puvodni"):
    import numpy as np
    prikaz = ["ffmpeg", "-v", "error", "-nostdin", "-i", str(cesta), "-map", "0:a:0"]
    if UPRAVY[uprava]:
        prikaz += ["-af", UPRAVY[uprava]]
    prikaz += ["-f", "f32le", "-ac", "1", "-ar", str(RATE), "pipe:1"]
    return np.frombuffer(subprocess.check_output(prikaz), dtype=np.float32)


def otisk(cesta):
    h = hashlib.sha256()
    with open(cesta, "rb") as f:
        for blok in iter(lambda: f.read(1 << 20), b""):
            h.update(blok)
    return h.hexdigest()


def uloz(cesta, data):
    cesta = Path(cesta)
    cesta.parent.mkdir(parents=True, exist_ok=True)
    docasny = cesta.with_name(cesta.name + ".tmp")
    docasny.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    docasny.replace(cesta)


def nacti(cesta):
    return json.loads(Path(cesta).read_text(encoding="utf-8"))


def cas(s):
    s = int(s)
    return f"{s // 3600:02}:{s % 3600 // 60:02}:{s % 60:02}"


def sekundy(text):
    return sum(float(x) * 60 ** i for i, x in enumerate(reversed(str(text).split(":"))))


def slova(text):
    return re.findall(r"\w+", re.sub(r"\[[^\]]*\]", " ", text).lower())
