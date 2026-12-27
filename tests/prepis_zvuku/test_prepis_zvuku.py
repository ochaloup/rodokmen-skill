"""Testy skillu rodokmen-prepis-zvuku bez modelů a bez zvuku. Spuštění: python3 tests/prepis_zvuku/test_prepis_zvuku.py"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[2] / "skills" / "rodokmen-prepis-zvuku" / "tools"
sys.path.insert(0, str(TOOLS))
import mluvci
import spolecne

SLOVA = [[1.0, 1.4, " Dobrý", 0.9], [1.4, 1.9, " den.", 0.9], [2.0, 2.5, " Kdy", 0.9], [2.5, 3.0, " zemřel?", 0.9],
         [9.0, 9.5, " V", 0.9], [9.5, 10.0, " roce", 0.9], [10.0, 11.0, " 1956.", 0.2]]


class Prepis(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        pruchod = dict(segmenty=[dict(od=1.0, do=11.0, text="x", slova=SLOVA)])
        for m in ("turbo", "large"):
            spolecne.uloz(self.d / f"n.{m}.puvodni.json", pruchod)
        spolecne.uloz(self.d / "metadata.json", dict(
            poznamka="Neověřeno poslechem.", mluvci={"A": "vnuk", "B": "děda"},
            nahravky={"n": dict(soubor="n.m4a", sha256="0", delka_s=60, nazev="Zkouška", kdy="1. 1. 2026", okolnosti="doma")}))

    def sestav(self, redakce):
        (self.d / "n.txt").write_text(redakce, encoding="utf-8")
        return subprocess.run([sys.executable, "-I", str(TOOLS / "sestav.py"), str(self.d / "n.txt"), str(self.d / "metadata.json"),
                               "n", str(self.d / "ven"), "--pruchody", str(self.d / "n.turbo.puvodni.json"), str(self.d / "n.large.puvodni.json")],
                              capture_output=True, text=True)

    def test_sestavi_a_oznaci(self):
        r = self.sestav("## 00:00:01 Úmrtí\nA: Dobrý den. Kdy zemřel?\nB?: V roce 1957. [nejisté?]\n*: hrají si děti\n")
        self.assertEqual(r.returncode, 0, r.stderr)
        zprava = json.loads((self.d / "ven/n.kontrola.json").read_text())
        self.assertEqual(zprava["cisla_bez_opory"], [dict(cas="00:00:01", cislo="1957")])
        self.assertEqual(zprava["nejista_mista"], [dict(cas="00:00:01", text="[nejisté?]")])
        md = (self.d / "ven/n.md").read_text()
        self.assertIn("**B?:** V roce 1957.", md)
        self.assertIn("*(hrají si děti)*", md)

    def test_neznamy_mluvci_a_prehozene_casy_jsou_chyba(self):
        self.assertNotEqual(self.sestav("## 00:00:01 X\nC: Dobrý den.\n").returncode, 0)
        self.assertNotEqual(self.sestav("## 00:00:09 X\nA: V roce\n## 00:00:01 Y\nB: Dobrý den.\n").returncode, 0)

    def test_spatny_radek_je_chyba(self):
        self.assertNotEqual(self.sestav("## 00:00:01 X\nbez mluvčího\n").returncode, 0)

    def test_repliky_se_deli_na_konci_vety_a_v_pauze(self):
        self.assertEqual([t for _, _, t in mluvci.repliky([dict(slova=SLOVA)])], ["Dobrý den.", "Kdy zemřel?", "V roce 1956."])

    def test_podklad_oznaci_nejiste_slovo(self):
        r = subprocess.run([sys.executable, "-I", str(TOOLS / "podklad.py"), str(self.d / "n.turbo.puvodni.json")], capture_output=True, text=True)
        self.assertIn("~1956.", r.stdout)

    def test_casy(self):
        self.assertEqual(spolecne.sekundy("01:02:03"), 3723)
        self.assertEqual(spolecne.cas(3723.9), "01:02:03")


if __name__ == "__main__":
    unittest.main()
