"""Test tools/namluveni.py: porovnání čísel, skript pro prohlížeč, opravy a jejich vložení.

Z kořene repozitáře: python3 -I tests/podcast/test_namluveni.py skills/rodokmen-podcast/tools
Vymyšlené texty, nic nestahuje, jen standardní knihovna.
"""
import contextlib, io, json, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import namluveni as n


def prepis(text):
    return [[w, i] for i, w in enumerate(text.split())]


TEXT = "Roku osmnáct set šedesát dva se oženil. Bylo mu osmačtyřicet let a měl patnáct set zlatých."
assert n.porovnej(TEXT, prepis("Roku 1862 se oženil. Bylo mu 48 let a měl 1500 zlatých.")) == []
assert n.porovnej(TEXT, prepis("Roku 1862 se oženil. Bylo mu osma čtyřicet let a měl 1 500 zlatých.")) == []
assert n.porovnej(TEXT, prepis("Roku 1862 se oženil. Bylo mu 48 let a měl patnáctset zlatých.")) == []
nalez, = n.porovnej(TEXT, prepis("Roku 1861 se oženil. Bylo mu 48 let a měl 1500 zlatých."))
assert nalez[:3] == (1, [1862], [1861]), nalez
nalez, = n.porovnej(TEXT, prepis("Roku 1862 se oženil. Měl 1500 zlatých."))
assert nalez[1:3] == ([48], []), nalez
assert n.porovnej(TEXT, [])[0][2] == []

with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
    d = Path(d)
    (d / "t.txt").write_text('Řekl: "ano" @CIL@ a `konec`\n\n<long pause>\n', encoding="utf-8")
    n.skript(d / "t.txt", d / "x.wav", d / "s.js", "Kore", "News", "model-x")
    js = (d / "s.js").read_text(encoding="utf-8")
    assert json.dumps((d / "t.txt").read_text(encoding="utf-8").strip(), ensure_ascii=False) in js
    assert "'Speaker 1 - ' + \"Kore\"" in js and "startsWith(\"News\")" in js and "@STYL@" not in js and str(d / "x.wav") in js

    for dil in ("a", "b"):
        (d / dil / "scenar").mkdir(parents=True)
        (d / dil / "zvuk").mkdir()
        (d / dil / "scenar" / "03_dum.txt").write_text(f"Text {dil}", encoding="utf-8")
        (d / dil / "zvuk" / "03_dum.wav").write_text("staré")
    n.opravy(d / "o", [f"{d}/a:03", f"{d}/b:03"])
    assert (d / "o" / "cely_dil.txt").read_text(encoding="utf-8") == "Text a\n\n<long pause>\n\nText b\n"
    (d / "o" / "zvuk").mkdir()
    (d / "o" / "zvuk" / "01_03_dum.wav").write_text("nové a")
    try:
        n.vloz(d / "o")
        raise AssertionError("chybějící část měla vložení zastavit")
    except SystemExit:
        assert (d / "a" / "zvuk" / "03_dum.wav").read_text() == "staré"
    (d / "o" / "zvuk" / "02_03_dum.wav").write_text("nové b")
    n.vloz(d / "o")
    assert [(d / x / "zvuk" / "03_dum.wav").read_text() for x in "ab"] == ["nové a", "nové b"]
print("OK")
