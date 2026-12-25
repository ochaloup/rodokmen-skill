"""Test nástrojů skillu rodokmen-cteni-knih: evidence snímků, porovnání jmen a čtení, zkouška naslepo. Nic nestahuje.

Z kořene repozitáře: python3 -I tests/cteni_knih/test_cteni_knih.py skills/rodokmen-cteni-knih
"""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image

T = Path(sys.argv[1] if len(sys.argv) > 1 else "skills/rodokmen-cteni-knih").resolve() / "tools"
VYSLEDKY = []
tmp = Path(tempfile.mkdtemp(prefix="cteni_"))
SKENY = tmp / "ocr/vca/a1/skeny"
SKENY.mkdir(parents=True)
HLAVA = "snimek\tdatum\ttyp\tobec\tosoby\tostatni\tjistota\tcetl\todkaz\ttext\n"


def check(nazev, ok, detail=""):
    VYSLEDKY.append(bool(ok))
    print(("OK  " if ok else "CHYBA ") + nazev + ("" if ok else f"\n    {detail}"))


def nastroj(jmeno, *args):
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", str(T / jmeno), *map(str, args)], capture_output=True, text=True,
                       encoding="utf-8", cwd=tmp, env=dict(os.environ, OCR_PRACE=str(tmp / "ocr")))
    return r.returncode, r.stdout + r.stderr


def snimek(n, w=400, h=300):
    Image.new("L", (w, h), n).save(SKENY / f"{n:04d}.jpg")


def cteni(soubor, *radky):
    (tmp / soubor).write_text(HLAVA + "".join(
        f"{s}\t{d}\tN\t{o}\t{os_}\t{ost}\tvysoká\tnovak + model 2026-12-25\t\t{t}\n" for s, d, o, os_, ost, t in radky),
        encoding="utf-8")


try:
    for n in (95, 96, 98):
        snimek(n)
    cteni("c.tsv", ("95L", "1735-01-01", "Holice", "dítě: Jan", "", "a"), ("95R", "1735-01-02", "Holice", "dítě: Jan", "", "b"),
          ("96L", "1735-01-03", "Holice", "dítě: Jan", "", "c"))
    check("najdi bez --zapis nic nezapíše", nastroj("stav.py", "najdi")[0] == 0 and not (tmp / "data").exists())
    nastroj("stav.py", "najdi", "--zapis")
    k, v = nastroj("stav.py", "napln", "vca/a1", "c.tsv", "stav=zapsáno", "rodokmen=ne", "index=1", "mapa=2")
    check("napln hlásí snímek bez zápisu", "[98]" in v, v)
    check("kniha s otevřeným snímkem není hotová", "\tne\t3\t3" in nastroj("stav.py", "knihy")[1])
    check("vyřazení bez důvodu neprojde", nastroj("stav.py", "nastav", "vca/a1", "98", "stav=vyřazeno")[0] == 1)
    nastroj("stav.py", "nastav", "vca/a1", "98", "stav=vyřazeno", "poznamka=kopie")
    nastroj("stav.py", "nastav", "vca/a1", "96", "navazuje=97")
    check("kniha hotová", "\tano\t2\t3" in nastroj("stav.py", "knihy")[1])
    check("over sedí se čtením", nastroj("stav.py", "over", "vca/a1", "c.tsv")[0] == 0)
    cteni("mene.tsv", ("95L", "1735-01-01", "Holice", "dítě: Jan", "", "a"))
    k, v = nastroj("stav.py", "over", "vca/a1", "mene.tsv")
    check("over pozná chybějící čtení", k == 1 and "nesrovnalostí: 2" in v, v)
    snimek(97)
    snimek(95, 900, 700)
    k, v = nastroj("stav.py", "najdi", "--zapis")
    check("nový, lepší i sousední snímek", all(x in v for x in ("Nové snímky: 1", "Lepší rozlišení: 1", "soused): 1")), v)
    check("hotová kniha se vrátí mezi nedokončené",
          "\tne\t3\t3\tnový 1, číst znovu 2, vyřazeno 1" in nastroj("stav.py", "knihy")[1])
    snimek(97, 100, 80)
    k, v = nastroj("stav.py", "najdi", "--zapis")
    check("menší obrázek evidenci nezmění", "nemění se): 1" in v and "Lepší rozlišení: 0" in v, v)

    casty = [("1L", f"1735-01-0{i}", "Holice 5", "dítě: Jan; otec: Jan Novák; matka: Anna", "", "x") for i in range(1, 7)]
    cteni("kniha.tsv", *casty, ("2L", "1736-01-01", "Holice 5", "dítě: Eva; otec: Jan Kovák; matka: Anna", "kmotr Petr Zlámal", "x"),
          ("3L", "1737-01-01", "Holice 7", "dítě: Eva; otec: Jan Dvořák; matka: Marie", "křestní list č. 5", "x"))
    cteni("fara.tsv", ("9L", "1750-01-01", "Holice", "dítě: Jan; otec: Karel Novák", "kmotr Jiří Dvořák", "x"))
    (tmp / "osoby.py").write_text('P = {1: {"n": "Jan Novák"}}\n', encoding="utf-8")
    v = nastroj("porovnej_jmena.py", "kniha.tsv", "--fara", "fara.tsv", "--rodokmen", "osoby.py")[1]
    check("záměna písmene proti knize i faře", "kniha+fara\tKovák\t1\t2L" in v, v)
    check("příjmení, které fara nezná", "nové\tZlámal" in v, v)
    check("dům a jméno ženy", "Holice 5, jan, žena anna" in v and "Holice 7" not in v, v)
    check("běžné příjmení se nehlásí", "\tDvořák\t" not in v, v)
    check("předek nalezen", "RODOKMEN 1 Jan Novák: 6×" in v, v)

    (tmp / "slovnik.tsv").write_text("druh\tpodoba\tvarianty\troky\tkde\npříjmení\tZlámal\t\t\t\nves\tKovák\t\t\t\n", encoding="utf-8")
    v = nastroj("porovnej_jmena.py", "kniha.tsv", "--fara", "fara.tsv", "--slovnik", "slovnik.tsv")[1]
    check("slovník místa: známé příjmení projde, ves se nebere", "Zlámal" not in v and "kniha+fara\tKovák" in v, v)

    prepis = tmp / "claude/projects/p/s/subagents/agent-1.jsonl"
    prepis.parent.mkdir(parents=True)
    zprava = '{"type":"assistant","message":{"id":"m1","model":"opus","usage":{"output_tokens":2000000}}}\n'
    prepis.write_text('{"type":"user","timestamp":"2026-12-25","message":{"content":"kniha_x/zadani_kontroly.md"}}\n' + zprava * 2,
                      encoding="utf-8")
    os.environ["CLAUDE_CONFIG_DIR"] = str(tmp / "claude")
    check("spotřeba podle kroku, zpráva jen jednou", "kontroly\topus\t1\t2.00" in nastroj("spotreba.py", "kniha_x")[1])
    check("spotřeba bez přepisu jen skončí", "vynech" in nastroj("spotreba.py", "jina")[1])

    cteni("a.tsv", ("1L", "1735-01-01", "Holice", "dítě: Jan; otec: Jan Novák", "", "Otecz Jan Nowak z Holicz"))
    cteni("b.tsv", ("1L", "1735-01-07", "Holice", "dítě: Jan; otec: Jan Kovák", "", "Otecz Jan Kowak z Holicz"))
    v = nastroj("porovnej_cteni.py", "a.tsv", "b.tsv")[1]
    check("rozdíl data a jména", all(x in v for x in ("DATUM", "jan novak×jan kovak")), v)
    check("shodná čtení bez rozdílu", "v údajích 0 v textu 0" in nastroj("porovnej_cteni.py", "a.tsv", "a.tsv")[1])

    nastroj("zkouska.py", "priprav", "kniha.tsv", "zk", 2, 3)
    s = (tmp / "zk/zk_1/seznam.tsv").read_text(encoding="utf-8").splitlines()
    check("zkouška vybere zápisy", len(s) == 4, s)
    check("hotový výběr se nepřepíše", nastroj("zkouska.py", "priprav", "kniha.tsv", "zk", 2, 3)[0] == 1)
    (tmp / "z.tsv").write_text("strana\tporadi\tdatum\tobec\tosoby\tostatni\tdoslova\n2L\t1\t1736-01-01\tHolice 5\t"
                               "dítě: Eva; otec: Jan Holub; matka: Anna\tkmotr Petr Zlámal\tx\n", encoding="utf-8")
    v = nastroj("zkouska.py", "porovnej", "kniha.tsv", "z.tsv")[1]
    check("zkouška najde jiné jméno", "JMÉNA Holub" in v and "s rozdílem 1" in v, v)
    check("pásy strany", nastroj("pasy.py", SKENY, "pom/a.png", "95L:0.1-0.4", "95R:0.2-0.5:0.1-0.9")[0] == 0
          and (tmp / "pom/a.png").exists())
finally:
    shutil.rmtree(tmp)
print(f"{sum(VYSLEDKY)} z {len(VYSLEDKY)} v pořádku")
sys.exit(0 if all(VYSLEDKY) else 1)
