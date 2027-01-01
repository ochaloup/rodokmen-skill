"""Testy mapky na stránce osoby v tools/export_web.py (mapka_osoby, hrob, muze_zit).

Z kořene repozitáře:
  python3 -I tests/mapa/test_mapka_osoby.py
  (Windows: python -I -X utf8 tests/mapa/test_mapka_osoby.py)
Údaje jsou vymyšlené, nic se nestahuje.
"""
import importlib.util, os, re, sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
spec = importlib.util.spec_from_file_location("export_web", os.path.join(REPO, "skills", "rodokmen", "tools", "export_web.py"))
ew = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ew)

MISTA = {"Holice": dict(re="Holic", lat=50.07, lon=15.99, hrbitov=[50.08, 16.0]),
         "Ostřetín": dict(re="Ostřetín", lat=50.05, lon=16.03),
         "Hradec": dict(re="Hrad(?:ec|ci)", lat=50.21, lon=15.83),
         "Nový Hradec": dict(re="Nov(?:ý|ém) Hrad(?:ec|ci)", lat=50.18, lon=15.85),
         "Chlum": dict(re="Chlum", lat=50.3, lon=15.7, hrbitov=[50.31, 15.71],
                       hrbitov_stary=dict(souradnice=[50.32, 15.72], do=1790, nazev="starý hřbitov")),
         "Plzeň": dict(re="Plze?[nň]", lat=49.75, lon=13.38, hrbitovy={"Ústřední hřbitov": [49.76, 13.42]})}
GEO = [(n, re.compile(e["re"]), e) for n, e in MISTA.items()]
vysledky = []


def ok(nazev, podminka, detail=""):
    vysledky.append(bool(podminka))
    print(("OK   " if podminka else "CHYBA"), nazev, "" if podminka else detail)


def mapka(*fakty, **kw):
    return [f"{p['t']}:{p['place']}" for p in ew.mapka_osoby(fakty, GEO, **kw)]


for nazev, fakty, cekam in [
    ("druhy údajů", ["* 1850 Holice čp. 7", "sedlák v Ostřetíně", "× 1880 Chlum, Marie Nová", "† 1910 Plzeň"],
     ["birth:Holice", "home:Ostřetín", "marriage:Chlum", "death:Plzeň"]),
    ("pohřeb u úmrtí", ["† 3. 4. 1850 Ostřetín, pohřben 5. 4. v Holicích"], ["grave:Holice, hřbitov", "death:Ostřetín"]),
    ("místo za středníkem není hrob", ["† 3. 4. 1850 Kotěhůlky, pohřbena 5. 4. v Lhotě; zápis uvádí narození v Holicích"], []),
    ("středník v závorce", ["† 1936 (noviny; 2. vydání) Holice"], ["death:Holice"]),
    ("křest za středníkem", ["* asi 1800 (27 let); pravděpodobně křest 1798 Holice"], ["birth:Holice"]),
    ("samostatný pohřeb", ["† (pohřeb) 5. 4. 1850 Holice"], ["grave:Holice, hřbitov"]),
    ("pojmenovaný hřbitov", ["† (pohřeb) Plzeň, Ústřední hřbitov"], ["grave:Plzeň, Ústřední hřbitov"]),
    ("starý hřbitov", ["† (pohřeb) 1780 Chlum"], ["grave:Chlum, starý hřbitov"]),
    ("nový hřbitov", ["† (pohřeb) 1795 Chlum"], ["grave:Chlum, hřbitov"]),
    ("obec bez hřbitova", ["† (pohřeb) 1795 Ostřetín"], ["grave:Ostřetín"]),
    ("původ nevěsty", ["× 1880 Marie Nová z Ostřetína"], []),
    ("místo v závorce", ["ženatý (Anna, * 1822 Holice)"], []),
    ("údaj o rodičích", ["sedlák v Ostřetíně, syn Karla, sedláka v Holicích", "otec Karel z Plzně"], ["home:Ostřetín"]),
    ("panství a mimo", ["chalupník v Ostřetíně, panství Holice", "sňatek zřejmě mimo Plzeň"], ["home:Ostřetín"]),
    ("delší název vyhrává", ["* 1850 Nový Hradec"], ["birth:Nový Hradec"]),
    ("přívlastek", ["* 1850 Chlum u Holic"], ["birth:Chlum"]),
    ("pořadí sňatku", ["1. × 1880 Holice, Marie Nová"], ["marriage:Holice"]),
    ("fara", ["* 1850 Ostřetín (fara Holice)"], ["birth:Ostřetín"]),
    # zápory
    ("nenalezený sňatek", ["× Marie, sňatek v Holicích 1701–1705 nenalezen"], []),
    ("nenalezený za čárkou", ["sňatek v Holicích, nenalezen"], []),
    ("kniha ho nemá", ["† po 1890, kniha zemřelých Holice za 1880–1890 ho nemá"], []),
    ("nezemřel", ["v Holicích do roku 1850 nezemřel"], []),
    ("zápor v jiné větě", ["* 1. 2. 1810 Holice; strom uvádí 1812, nepotvrzeno"], ["birth:Holice"]),
    ("zápor v závorce o jiném", ["sedlák v Holicích (rodiče nenalezeni)"], ["home:Holice"]),
    ("nedoloženo v závorce místo neruší", ["pokřtěna 1700 v Holicích (nedoloženo)"], ["birth:Holice"]),
    ("jen možný křest", ["možná pokřtěna 1690 v Holicích (nedoloženo)"], []),
    ("nenalezen v rejstříku", ["* 1801 Holice, nenalezen v rejstříku"], ["birth:Holice"]),
    ("nenalezen v jiné matrice", ["* 1801 Holice (nenalezen v matrice Ostřetín)"], ["birth:Holice"]),
    ("zápor v závorce uprostřed", ["Holice (nenalezena matka), sedlák"], ["home:Holice"]),
    ("zápor v další větě", ["* 1801 Holice. Křest otce nenalezen"], ["birth:Holice"]),
    ("zápor za pomlčkou", ["* 1801 Holice – křest otce nenalezen"], ["birth:Holice"]),
    ("rozmezí let není konec věty", ["v Holicích 1867 – 1883 nezemřel"], []),
    ("už není sedlákem", ["v Holicích už není sedlákem"], ["home:Holice"]),
    ("už tam není", ["1880 v Holicích už není ani on, ani Marie"], []),
    ("knihkupec není kniha", ["knihkupec v Holicích děti nemá"], ["home:Holice"]),
    ("není známo", ["sedlák v Holicích není uveden jako svobodný"], ["home:Holice"]),
    # sňatek uvnitř údaje a jiné začátky
    ("sňatek uprostřed", ["tovaryš, × 1. 2. 1800 Holice, Anna"], ["marriage:Holice"]),
    ("bydliště a sňatek", ["z Ostřetína čp. 1, × 1800 Holice"], ["marriage:Holice", "home:Ostřetín"]),
    ("narození a sňatek", ["* 1770, × 1800 Holice"], ["marriage:Holice"]),
    ("sňatek dcery", ["dcera Marie × 1. 2. 1800 Holice"], []),
    ("sňatek syna", ["syn Jan * 1770, × 1800 Holice"], []),
    ("podruhé", ["podruhé × 1700 Holice, Marie z Ostřetína"], ["marriage:Holice"]),
    ("slovy", ["narozen v Holicích", "zemřela 1850 v Ostřetíně", "pravděpodobně * 1850 Chlum"], ["birth:Holice", "death:Ostřetín", "birth:Chlum"]),
    ("datum pohřbu", ["† 1. 2. 1800 (pohřeb) Holice, vdova"], ["grave:Holice, hřbitov"]),
    ("krátké datum a pohřeb jinde", ["† únor 1800 Ostřetín, pohřben v Holicích"], ["grave:Holice, hřbitov", "death:Ostřetín"]),
    ("událost příbuzného", ["křest vnuka 1800 v Holicích", "svatba dcery v Holicích"], []),
    ("jiné psaní jména", ["v Ostřetíně psána Nováková", "v křtu psán z Holic"], ["home:Ostřetín"]),
    ("vlnovka", ["~ 3. 4. 1850 Holice", "~1850 sedlák v Ostřetíně"], ["birth:Holice", "home:Ostřetín"]),
    ("dva sňatky v údaji", ["× 1. 1800 Holice, Marie; × 2. 1810 Chlum, Anna"], ["marriage:Chlum", "marriage:Holice"]),
    ("smrt jiného", ["zemřela mu manželka 1850 v Holicích"], []),
    # domovská obec, vrchnost, kmotr, přídavné jméno
    ("domovská obec", ["podruh v Ostřetíně, domovská příslušnost do Holic", "domovská obec Holice"], ["home:Ostřetín"]),
    ("poddaný", ["sedlák v Ostřetíně, poddaný pánů z Holic", "poddaný panství Holice", "poddaný Holic"], ["home:Ostřetín"]),
    ("poddaný ve vsi", ["poddaný v Holicích"], ["home:Holice"]),
    ("kmotr jinde", ["podruh v Ostřetíně, 1801; 1800 kmotr v Holicích"], ["home:Ostřetín"]),
    ("jen kmotr", ["kmotr v Holicích 1800"], ["home:Holice"]),
    ("kmotr a sedlák", ["častý kmotr, sedlák v Holicích", "sedlák v Ostřetíně"], ["home:Holice", "home:Ostřetín"]),
    ("příjmení podle obce", ["podruh u Jana Chlumského v Ostřetíně"], ["home:Ostřetín"]),
    ("nevěsta sloužila jinde", ["× 1880 Marie Nová, děvečka v Holicích"], []),
    ("odkud byl není místo úmrtí", ["† 3. 4. 1850 Kotěhůlky čp. 5; kovář z Holic"], []),
    ("odkud byl za místem úmrtí", ["† 1850 Ostřetín, kovář z Holic"], ["death:Ostřetín"]),
    ("odkud byl není místo narození", ["* 1850 Kotěhůlky, syn sedláka z Holic"], []),
    ("poddaný kláštera", ["sedlák v Ostřetíně, poddaný kláštera Holice"], ["home:Ostřetín"]),
    ("bez známé obce", ["* 1850 Kotěhůlky", "sedlák"], []),
]:
    v = mapka(*fakty)
    ok(nazev, v == cekam, f"{v} místo {cekam}")
ok("bydliště manžela u ženy", mapka("1. × Jan Nový, kovář v Holicích", muz=False) == ["home:Holice"])
ok("fara jen s mapa_fary", mapka("pokřtěn 1850, fara Holice") == [] and mapka("pokřtěn 1850, fara Holice", fary=True) == ["birth:Holice"])

for nazev, y, fakty, note, gen, cekam in [
    ("žijící podle poznámky", "* 1900", [], "Žijící – údaje jen základní.", 1, True),
    ("mladší 100 let bez úmrtí", "* 1960", [], "", 1, True),
    ("starší 100 let", "* 1880", [], "", 3, False),
    ("zemřelý podle roků", "1930–2001", [], "", 2, False),
    ("rozsah roku narození", "* 1930–1935", [], "", 1, True),
    ("dlouhý rozsah let", "* 1930–2001", [], "", 1, False),
    ("zemřelý slovy", "* 1960", ["zemřel 2020 v Holicích"], "", 1, False),
    ("smrt manžela není její", "* 1960", ["zemřel jí manžel 2020"], "", 1, True),
    ("zemřelý podle údaje", "* 1960", ["† 2020 Holice"], "", 1, False),
    ("žijící s rozmezím roků", "1930–1990", [], "Žijící", 1, True),
    ("jen poslední zmínka", "1930 – po 1990", [], "", 1, True),
    ("prarodič bez roku", "", [], "", 2, True),
    ("vzdálený předek bez roku", "", [], "", 6, False),
]:
    v = ew.muze_zit(dict(y=y, facts=fakty, note=note, gen=gen), 2026)
    ok(nazev, v is cekam, v)

print(f"{sum(vysledky)}/{len(vysledky)}")
sys.exit(not all(vysledky))
