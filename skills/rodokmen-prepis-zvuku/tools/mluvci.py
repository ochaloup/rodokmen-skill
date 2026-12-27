"""Rozliší hlasy nad větami z průchodu rozpoznej.py; všechny nahrávky dohromady, takže A je všude týž hlas."""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from spolecne import RATE, cas, nacti, uloz, zvuk


def repliky(segmenty, mezera=0.6, nejvic=8.0):
    """Dělí slova na kousky v pauzách a na konci vět, tam se mluvčí střídají."""
    ven, ted = [], []
    for w in (w for s in segmenty for w in s["slova"]):
        if ted and (w[0] - ted[-1][1] > mezera or w[1] - ted[0][0] > nejvic
                    or (re.search(r"[.?!]$", ted[-1][2].strip()) and ted[-1][1] - ted[0][0] > 0.8)):
            ven.append(ted)
            ted = []
        ted.append(w)
    return [(r[0][0], r[-1][1], "".join(x[2] for x in r).strip()) for r in ven + ([ted] if ted else [])]


def shlukni(vektory, vahy, prah, nejvic):
    """Spojuje nejpodobnější skupiny (průměrná vazba), dokud je podobnost nad prahem nebo je skupin moc."""
    import numpy as np
    skupiny = [[i] for i in range(len(vektory))]
    soucty = [v * w for v, w in zip(vektory, vahy)]
    x = np.array([s / np.linalg.norm(s) for s in soucty])
    podob = x @ x.T
    np.fill_diagonal(podob, -1)
    while len(skupiny) > 1:
        i, j = divmod(int(np.argmax(podob)), len(skupiny))
        if podob[i, j] < prah and len(skupiny) <= nejvic:
            break
        i, j = min(i, j), max(i, j)
        skupiny[i] += skupiny.pop(j)
        soucty[i] = soucty[i] + soucty.pop(j)
        x = np.delete(x, j, 0)
        podob = np.delete(np.delete(podob, j, 0), j, 1)
        x[i] = soucty[i] / np.linalg.norm(soucty[i])
        podob[i] = podob[:, i] = x @ x[i]
        podob[i, i] = -1
    return skupiny, x


def main():
    p = argparse.ArgumentParser()
    p.add_argument("model", type=Path, help="modely/mluvci/hlasy.onnx")
    p.add_argument("vystup", type=Path)
    p.add_argument("dvojice", nargs="+", help="nahrávka=průchod.json")
    p.add_argument("--prah", type=float, default=0.45, help="vyšší = víc hlasů")
    p.add_argument("--nejvic", type=int, default=12, help="nejvýš tolik hlasů")
    p.add_argument("--vlakna", type=int, default=6)
    a = p.parse_args()
    import numpy as np
    vse, pamet = [], a.vystup / "otisky_hlasu.npz"
    stare = dict(np.load(pamet)) if pamet.exists() else {}
    otiskar = None
    for d in a.dvojice:
        nahravka, pruchod = d.rsplit("=", 1)
        jmeno = Path(pruchod).name.split(".")[0]
        kusy = repliky(nacti(pruchod)["segmenty"])
        klic = f"{jmeno}-{len(kusy)}"
        if klic not in stare:
            if otiskar is None:
                import sherpa_onnx as so
                otiskar = so.SpeakerEmbeddingExtractor(so.SpeakerEmbeddingExtractorConfig(model=str(a.model), num_threads=a.vlakna))
            audio, v = zvuk(nahravka, "vyrovnana"), []
            for od, do, _ in kusy:
                stred, pul = (od + do) / 2, max(do - od, 1.0) / 2
                proud = otiskar.create_stream()
                proud.accept_waveform(RATE, audio[max(0, int((stred - pul) * RATE)):int((stred + pul) * RATE)])
                proud.input_finished()
                x = np.array(otiskar.compute(proud))
                v.append(x / np.linalg.norm(x))
            stare[klic] = np.array(v)
            a.vystup.mkdir(parents=True, exist_ok=True)
            np.savez(pamet, **stare)
        vse += [(jmeno, od, do, t, x) for (od, do, t), x in zip(kusy, stare[klic])]
        print(jmeno, len(kusy), "replik", flush=True)
    # střed hlasu určují jen dost dlouhé repliky, krátké se k němu přiřadí
    dlouhe = [i for i, k in enumerate(vse) if k[2] - k[1] >= 2.0]
    skupiny, _ = shlukni([vse[i][4] for i in dlouhe], [vse[i][2] - vse[i][1] for i in dlouhe], a.prah, 10 ** 9)
    delka = lambda s: sum(vse[dlouhe[i]][2] - vse[dlouhe[i]][1] for i in s)
    skupiny = sorted(skupiny, key=delka, reverse=True)[:a.nejvic]
    stredy = np.array([sum(vse[dlouhe[i]][4] * (vse[dlouhe[i]][2] - vse[dlouhe[i]][1]) for i in s) for s in skupiny])
    stredy /= np.linalg.norm(stredy, axis=1, keepdims=True)
    podle = {}
    for jmeno, od, do, t, x in vse:
        s = stredy @ x
        poradi = np.argsort(-s)
        rozdil = float(s[poradi[0]] - s[poradi[1]]) if len(s) > 1 else 1.0
        jiste = do - od >= 1.0 and s[poradi[0]] >= 0.35 and rozdil >= 0.08
        podle.setdefault(jmeno, []).append([od, do, chr(65 + int(poradi[0])), bool(jiste), round(float(s[poradi[0]]), 2), round(rozdil, 2), t])
    print("podobnost hlasů mezi sebou:\n", np.round(stredy @ stredy.T, 2))
    for jmeno, r in podle.items():
        uloz(a.vystup / f"{jmeno}.mluvci.json", dict(prah=a.prah, repliky=r))
        cas_hlasu = {}
        for od, do, h, *_ in r:
            cas_hlasu[h] = cas_hlasu.get(h, 0) + do - od
        print(jmeno, ", ".join(f"{h} {cas(s)}" for h, s in sorted(cas_hlasu.items(), key=lambda x: -x[1])),
              f"| jistých replik {sum(x[3] for x in r)}/{len(r)}")


if __name__ == "__main__":
    main()
