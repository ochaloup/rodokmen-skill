# Instalace, složky a příkazy

Potřeba je `ffmpeg`, Python 3.10+ a asi 5 GB místa. Grafická karta není nutná. Na notebooku (20 vláken, bez karty) trval Turbo
asi polovinu délky nahrávky a plný model zhruba tolik, kolik nahrávka trvá, když běžely oba naráz.

```
python3 -m venv pracovni/prepis_zvuku/venv
pracovni/prepis_zvuku/venv/bin/pip install faster-whisper==1.2.1 sherpa-onnx spylls
pracovni/prepis_zvuku/venv/bin/python -I ZVUK_DIR/tools/modely.py pracovni/prepis_zvuku
```
Český slovník `cs_CZ.dic` a `cs_CZ.aff` (hunspell, má ho LibreOffice) dej do `modely/slovnik/`.

## Složky
```
pracovni/prepis_zvuku/          mimo git
  venv/  modely/
  nahravky/<sada>/              originály, názvy neměnit
  prace/<sada>/
    metadata.json               okolnosti, nahrávky, mluvčí
    pruchody/<klíč>.<model>.<úprava>.json
    mluvci/  redakce/<klíč>.txt  povolena.txt
data/deniky/<sada>/             <klíč>.md, metadata.json, KONTROLA.md, VYTEZENI.md
```
Pracovní složka není v gitu. Připomeň uživateli zálohu zvuku jinam než na tento disk.

## Příkazy (`PY` = `pracovni/prepis_zvuku/venv/bin/python -I`)
```
PY ZVUK_DIR/tools/rozpoznej.py <nahrávka> <průchod.json> --model modely/large-v3-turbo [--uprava vyrovnana] [--napoveda "Jméno, Obec"]
PY ZVUK_DIR/tools/mluvci.py modely/mluvci/hlasy.onnx prace/<sada>/mluvci "<nahrávka>=<průchod.json>" …
PY ZVUK_DIR/tools/podklad.py prace/<sada>/pruchody/<klíč>.*.json --mluvci prace/<sada>/mluvci/<klíč>.mluvci.json --od 10:00 --do 20:00
PY ZVUK_DIR/tools/sestav.py redakce/<klíč>.txt metadata.json <klíč> <výstup> --pruchody … --slovnik modely/slovnik/cs_CZ --povolena povolena.txt
PY ZVUK_DIR/tools/vytezeno.py data/deniky/<sada>/VYTEZENI.md data/deniky/<sada>/<klíč>.md …
```
V podkladu značí `~` slovo s nízkou jistotou a `A?` nejistý hlas.

## Redakce
```
## 00:01:23 Téma úseku
A: Věta. [nejisté slovo?] [nesrozumitelné]
B?: Odpověď nejistého mluvčího.
*: děti si hrají, hovor stranou
```

## VYTEZENI.md
Nadpis je klíč nahrávky, čas je začátek tématu. Víc faktů v tématu = víc řádků se stejným časem.
```
## 10_30
| Téma | Co zaznělo | Co má rodokmen | Výsledek |
|---|---|---|---|
| 00:01:23 | bratr Jan učil v Brně | Jan * 1906, povolání chybí | doplňuje: udaje_od_rodiny |
| 00:04:10 | děti si hrají | – | vynecháno: netýká se rodiny |
```

## metadata.json
```json
{"nazev": "…", "poznamka": "věta o spolehlivosti, jde do každého přepisu",
 "mluvci": {"A": "kdo to je a podle čeho"},
 "nahravky": {"<klíč>": {"soubor": "…", "sha256": "…", "delka_s": 0, "nazev": "…", "kdy": "…", "okolnosti": "…"}}}
```

## Výřez s potlačeným větrem
Čas začátku výřezu pak přičti k časům ve výsledku.
```bash
ffmpeg -ss <od s> -to <do s> -i "<nahrávka>" -ac 1 -ar 16000 -af "highpass=f=150,lowpass=f=6500,afftdn=nr=12:nf=-30,dynaudnorm=f=250:g=11:m=8" vyrez.wav
```
