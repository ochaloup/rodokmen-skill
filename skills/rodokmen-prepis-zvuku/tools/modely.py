"""Stáhne modely do <složka>/modely. Po síti jdou jen váhy modelů, nahrávky nikdy."""
import os
import shutil
import sys
from pathlib import Path

MODELY = {
    "large-v3-turbo": ("mobiuslabsgmbh/faster-whisper-large-v3-turbo", None),
    "large-v3": ("Systran/faster-whisper-large-v3", None),
    "mluvci": ("csukuangfj/sherpa-onnx-pyannote-segmentation-3-0", ["model.onnx", "LICENSE"]),
}
HLASY = ("csukuangfj/speaker-embedding-models", "wespeaker_en_voxceleb_resnet34_LM.onnx")


def main():
    if len(sys.argv) != 2:
        raise SystemExit("použití: modely.py <složka přepisů>")
    cil = Path(sys.argv[1]) / "modely"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"
    from huggingface_hub import hf_hub_download, snapshot_download
    for jmeno, (repo, soubory) in MODELY.items():
        slozka = cil / jmeno
        if any(slozka.glob("model.*")):
            print("už je:", slozka)
            continue
        vzory = soubory or ["config.json", "preprocessor_config.json", "model.bin", "tokenizer.json", "vocabulary.*"]
        snapshot_download(repo, local_dir=slozka, token=False, allow_patterns=vzory)
        print("staženo:", slozka)
    hlasy = cil / "mluvci" / "hlasy.onnx"
    if not hlasy.exists():
        stazeno = hf_hub_download(HLASY[0], HLASY[1], local_dir=cil / "mluvci", token=False)
        shutil.move(stazeno, hlasy)
    print("staženo:", hlasy)


if __name__ == "__main__":
    main()
