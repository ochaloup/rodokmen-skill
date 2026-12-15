"""Celý díl jedním namluvením: text s pauzami a rozdělení nahrávky na části.

Použití:
  python3 -I cely_dil.py text <složka dílu>
      Spojí části scenar/NN_*.txt do <složka dílu>/cely_dil.txt, mezi části dá <long pause>.
  python cely_dil.py rozdel <složka dílu> <model> <nahrávka.wav> [--kontrola]
      Najde začátky částí v nahrávce celého dílu a uloží je jako zvuk/<název části>.wav.
      Přepisuje jen pár vteřin za pauzami kolem místa, kde část podle počtu slov má začínat.
      --kontrola přepíše navíc celé části a vypíše místa, kde řeč nesedí s textem.
<model> je název nebo složka modelu pro faster-whisper. Rozdělení potřebuje faster-whisper, numpy a ffmpeg."""
import difflib
import re
import subprocess
import sys
import unicodedata
import wave
from pathlib import Path

SR = 16000
OKNO = 6.0
ROZPETI = 60.0
KANDIDATU = 10
STACI = 0.8
MINIMUM = 0.5
PAUZA = "<long pause>"


def slova(text):
    text = unicodedata.normalize("NFD", re.sub(r"<[^>]*>", " ", text.lower()))
    return re.findall(r"\w+", "".join(z for z in text if not unicodedata.combining(z)))


def casti(dil):
    return [(p.stem, p.read_text(encoding="utf-8")) for p in sorted((dil / "scenar").glob("[0-9]*.txt"))]


def text(dil):
    cil = dil / "cely_dil.txt"
    cil.write_text(f"\n\n{PAUZA}\n\n".join(t.strip() for _, t in casti(dil)) + "\n", encoding="utf-8")
    print(cil, len(casti(dil)), "částí")


def ticha(x):
    import numpy as np
    n = SR // 50
    e = np.sqrt(np.mean(x[: len(x) // n * n].reshape(-1, n) ** 2, axis=1))
    prah = 0.03 * np.percentile(e, 95)
    vysledek, zac = [], None
    for i, v in enumerate(np.append(e, 1)):
        if v < prah:
            zac = i if zac is None else zac
        elif zac is not None:
            vysledek.append(((i - zac) / 50, zac / 50, i / 50))
            zac = None
    return vysledek


def rozdel(dil, model, nahravka, kontrola):
    import numpy as np
    from faster_whisper import WhisperModel

    texty = [(nazev, slova(t)) for nazev, t in casti(dil)]
    def nacti(*volby):
        return subprocess.run(["ffmpeg", "-v", "error", "-i", nahravka, "-f", "s16le", "-ac", "1", *volby, "-"],
                              capture_output=True, check=True).stdout
    with wave.open(nahravka) as w:
        puvodni = w.getframerate()
    plne = np.frombuffer(nacti(), np.int16)
    x = np.frombuffer(nacti("-ar", str(SR)), np.int16).astype(np.float32) / 32768
    delka = len(x) / SR
    m = WhisperModel(model, device="cpu", compute_type="int8")

    def prepis(a, b):
        return slova(" ".join(s.text for s in m.transcribe(x[int(a * SR):int(b * SR)], language="cs", beam_size=1)[0]))

    def shoda(slysim, ocekavam):
        return difflib.SequenceMatcher(None, slysim, ocekavam[: len(slysim) + 3], autojunk=False).ratio()

    pauzy = [t for t in ticha(x) if t[0] >= 0.5]
    celkem = sum(len(w) for _, w in texty)
    print(f"{Path(nahravka).name}: {delka:.0f} s, {len(texty)} částí")
    print(f"{texty[0][0]}: 0.0 s, shoda začátku {shoda(prepis(0, OKNO), texty[0][1]):.2f}")
    rezy, posun, drive = [0.0], 0.0, 0
    for k in range(1, len(texty)):
        drive += len(texty[k - 1][1])
        cekam = drive / celkem * delka + posun
        blizko = sorted((t for t in pauzy if abs(t[2] - cekam) < ROZPETI and t[2] > rezy[-1] + 5),
                        key=lambda t: abs(t[2] - cekam))[:KANDIDATU]
        nej = (0.0, None)
        for t in blizko:
            s = shoda(prepis(t[2] - 0.3, t[2] + OKNO), texty[k][1])
            nej = max(nej, (s, t), key=lambda v: v[0])
            if nej[0] >= STACI:
                break
        if nej[1] is None or nej[0] < MINIMUM:
            sys.exit(f"{texty[k][0]}: začátek kolem {cekam:.0f} s nenalezen (nejlepší shoda {nej[0]:.2f}). Nic neukládám.")
        t = nej[1]
        rezy.append((t[1] + t[2]) / 2)
        posun = t[2] - drive / celkem * delka
        print(f"{texty[k][0]}: {t[2]:.1f} s (čekáno {cekam:.0f}), pauza {t[0]:.1f} s, shoda {nej[0]:.2f}")
    rezy.append(delka)

    if kontrola:
        for (nazev, ocekavam), a, b in zip(texty, rezy, rezy[1:]):
            sm = difflib.SequenceMatcher(None, prepis(a, b), ocekavam, autojunk=False)
            print(f"kontrola {nazev}: shoda {sm.ratio():.2f}")
            for op, i0, i1, j0, j1 in sm.get_opcodes():
                if op != "equal" and max(i1 - i0, j1 - j0) >= 4:
                    print("   text:", " ".join(ocekavam[j0:j1]))
                    print("   slyš:", " ".join(sm.a[i0:i1]))

    cil = dil / "zvuk"
    cil.mkdir(exist_ok=True)
    for (nazev, _), a, b in zip(texty, rezy, rezy[1:]):
        with wave.open(str(cil / f"{nazev}.wav"), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(puvodni)
            w.writeframes(plne[int(a * puvodni):int(b * puvodni)].tobytes())
    print("uloženo do", cil)


def main():
    a = [v for v in sys.argv[1:] if not v.startswith("--")]
    if len(a) == 2 and a[0] == "text":
        text(Path(a[1]))
    elif len(a) == 4 and a[0] == "rozdel":
        rozdel(Path(a[1]), a[2], a[3], "--kontrola" in sys.argv)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
