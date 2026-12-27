# Co se zkoušelo a co z toho plyne

Zkušenosti z listopadu a prosince 2026: 16 nahrávek jednoho pamětníka (14 hodin), 3 kratší rozhovory a rodinné setkání se 6 nahrávkami, zčásti venku.
Přepis ověřený poslechem k dispozici nebyl, nejde tedy o měření přesnosti.

## Vývoj postupu
1. **Prostý Turbo.** Text byl kompletní, ale zkomolený. Místy se zacyklil (jedno jméno desítkykrát, stovky „HA“).
   Příznak dokončení neznamená, že je přepis správně.
2. **Druhý průchod s vyrovnanou hlasitostí a redakce.** Čitelnější text. Odhalil rozdíly, které mění rodokmen:
   dvě jména lišící se jedním písmenem (otec, nebo syn?), úmrtí **1916** nebo **2016**. Porovnání průchodů hlavně ukazuje, kam se podívat.
3. **Zkouška na 18 minutách** (6 úseků, Turbo a plný large-v3, nápověda jmen, úprava hlasitosti):
   - rozhodla ochrana proti zacyklení a vypnuté navazování na předchozí text, ne velikost modelu;
   - plný model někde pomohl, jinde uškodil (křestní jméno → „jedenáct“), proto je to druhý průchod, ne náhrada;
   - nápověda jmen a vyrovnaná hlasitost pomohly jen místy.
4. **Spojení s ručními popisky** (515 popisků s časy). Jméno se opravilo, jen když ho podpořil popisek ze stejného času. Každá
   oprava má původní znění, nové znění a důvod.
5. **Slovní korektura z kontextu**, 349 oprav po jednom výskytu („dvůškoviny“ → „lůžkoviny“). Skript hlídal, že se nezměnilo žádné
   jméno, číslo ani hovorový tvar (`jabka`, `zejtra`, `kerej`). Nikdy plošné nahrazování.
6. **Tři průchody a redakce po replikách** (třetí rozhovor). Nejčitelnější výsledek, z něj vychází dnešní postup. Televize v pozadí se
   poznala jen podle obsahu.

## Typické chyby automatu
| Co se stane | Jak to poznat |
|---|---|
| vymyšlená věta v tichu („Titulky vytvořil…“, „Děkujeme za sledování“) | nesouvisí s hovorem, vysoké `ticho` |
| zacyklení slova | vysoké `opakovani` |
| běžné slovo místo jména (příjmení bez prvního písmene, `Riberce` = Liberce) | věta nedává smysl, v okolí je řeč o rodině |
| splynutí dvou mluvčích do jedné věty | věta si odporuje nebo si sama odpovídá |
| vynechaný tichý mluvčí | mezera, na kterou další replika odpovídá |
| záměna čísla (1916/2016, devatenáct/devadesát) | nesedí s věkem nebo s jiným rokem |

## Nastavení
Je v `tools/rozpoznej.py`. Omezení opakování může zkrátit i skutečné opakování v řeči. Původní zvuk plošně neodšumovat.
Některé staré nahrávky mají vzorkování jen 8 kHz, chybějící detail nic nevrátí. Zkontroluj, jestli se liší levý a pravý kanál; mobily
často nahrají dvakrát totéž.

## Mluvčí
Hotové rozdělení mluvčích (pyannote v `sherpa-onnx`) našlo na 24 minutách venkovní procházky 95 „hlasů“. Proto `mluvci.py` dělí
řeč podle vět z přepisu a shlukuje hlasové otisky z celé sady.

## Nahrávka z procházky (vítr, víc lidí, děti)
- **Nápověda jmen uškodila.** Na hlučném místě model vypsal místo řeči seznam napovězených jmen a jednou i webovou adresu. Jméno, které
  má jen průchod s nápovědou, zůstává `[?]`.
- **Pomohl výřez 3–4 minuty s potlačeným větrem** (příkaz v `prikazy.md`). Některá slova vrátil až on.
- **Hlasové otisky přes celou sadu** rozdělily hlavní mluvčí spolehlivě, protože tišší nahrávky z domova určily hlas i pro procházku.
  Hotová diarizace pyannote ve stejné situaci našla 95 hlasů.
- Bez grafické karty běžel Turbo asi 0,4násobek a plný model 0,6–0,8násobek délky nahrávky. Tři průchody najednou se navzájem brzdí.
- Čekat na jiný proces přes `pgrep -f` nejde, příkaz najde sám sebe. Čekej na `"hotovo": true` ve výstupu.

## Co selhalo při vytěžení
Přepis byl v pořádku, ale údaje se z něj vypsaly jednou a z paměti. Až druhé čtení proti datům doplnilo sourozence, příčinu úmrtí
a příbuznou, kterou rodokmen už znal. Uživatel mezitím odpovídal na otázku, na kterou odpovídala data, a jméno z průchodu s nápovědou
se ukázalo jako chybné. Proto je vytěžení vlastní krok.
