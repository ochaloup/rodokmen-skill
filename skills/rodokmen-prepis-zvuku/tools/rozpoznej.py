"""Jeden automatický průchod nahrávkou (Faster Whisper, čeština, časy slov). Po přerušení naváže."""
import argparse
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from spolecne import RATE, nacti, otisk, uloz, zvuk

NASTAVENI = dict(
    language="cs", task="transcribe", beam_size=5, temperature=0, condition_on_previous_text=False,
    vad_filter=True, vad_parameters=dict(threshold=0.35, min_silence_duration_ms=1000, speech_pad_ms=400),
    repetition_penalty=1.05, no_repeat_ngram_size=6, word_timestamps=True)


def hranice(audio, delka=180, okoli=30):
    """Řeže v nejtišším místě kolem každé třetí minuty, aby se nepůlila slova."""
    import numpy as np
    rezy, konec = [0], len(audio)
    while konec - rezy[-1] > (delka + okoli) * RATE:
        od = rezy[-1] + (delka - okoli) * RATE
        okno = audio[od:od + 2 * okoli * RATE]
        krok = RATE // 2
        sily = [float(np.mean(okno[i:i + krok] ** 2)) for i in range(0, len(okno) - krok, krok // 2)]
        rezy.append(od + int(np.argmin(sily)) * (krok // 2) + krok // 2)
    return list(zip(rezy, rezy[1:] + [konec]))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("nahravka", type=Path)
    p.add_argument("vystup", type=Path)
    p.add_argument("--model", type=Path, required=True)
    p.add_argument("--uprava", choices=["puvodni", "vyrovnana"], default="puvodni")
    p.add_argument("--napoveda", help="krátký seznam OVĚŘENÝCH jmen; může podsouvat slova, která nezazněla")
    p.add_argument("--vlakna", type=int, default=8)
    a = p.parse_args()
    nastaveni = dict(NASTAVENI, **({"hotwords": a.napoveda} if a.napoveda else {}))
    klic = dict(zdroj=a.nahravka.name, sha256=otisk(a.nahravka), model=a.model.name, uprava=a.uprava, nastaveni=nastaveni)
    stav = nacti(a.vystup) if a.vystup.exists() else {}
    if any(stav.get(k) != v for k, v in klic.items()):
        stav = dict(klic, hotovo=False, dalsi=0, segmenty=[])
    if stav["hotovo"]:
        print("už hotovo:", a.vystup)
        return
    os.environ["HF_HUB_OFFLINE"] = "1"
    from faster_whisper import WhisperModel
    audio = zvuk(a.nahravka, a.uprava)
    kusy = hranice(audio)
    model = WhisperModel(str(a.model), device="cpu", compute_type="int8", cpu_threads=a.vlakna, local_files_only=True)
    zacatek = time.monotonic()
    for n in range(stav["dalsi"], len(kusy)):
        od, do = kusy[n]
        posun = od / RATE
        segmenty, _ = model.transcribe(audio[od:do], **nastaveni)
        for s in segmenty:
            if s.text.strip():
                stav["segmenty"].append(dict(
                    od=round(posun + s.start, 2), do=round(posun + s.end, 2), text=s.text.strip(),
                    jistota=round(s.avg_logprob, 3), ticho=round(s.no_speech_prob, 3), opakovani=round(s.compression_ratio, 2),
                    slova=[[round(posun + w.start, 2), round(posun + w.end, 2), w.word, round(w.probability, 3)] for w in s.words or []]))
        stav["dalsi"] = n + 1
        uloz(a.vystup, stav)
        print(f"{a.vystup.name}: {do / RATE:.0f}/{len(audio) / RATE:.0f} s, běží {time.monotonic() - zacatek:.0f} s", flush=True)
    stav.update(hotovo=True, delka=len(audio) / RATE)
    uloz(a.vystup, stav)
    print("HOTOVO", a.vystup, len(stav["segmenty"]), "segmentů")


if __name__ == "__main__":
    main()
