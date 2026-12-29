# Co znamená doučit model (výklad pro člověka)

Čti, když se uživatel ptá, jak učení funguje, nebo si ho chce vyzkoušet. Pravidla pro práci (kolik řádků, kdy učit, stupně
kontroly) jsou jen v `cteni.md`. Řádky v ukázkách jsou vymyšlené podle skutečných chyb, čísla jsou změřená.

## V jedné minutě
- **Model** dostane obrázek jednoho řádku a vrátí text.
- **Doučit** ho znamená ukázat mu řádky se správným přepisem a nechat ho měnit vlastní nastavení, dokud se neplete méně.
- Nezačíná se od nuly. Vezme se model, který už číst umí, a zvyká si na nového písaře. Proto stačí desítky až stovky řádků.
- Učí se malé místní modely na počítači uživatele. Claude se neučí, ten dostává jen zadání a výřezy.

Přirovnání: student umí číst a dostane sešit jednoho faráře. Po padesáti řádcích s nápovědou ví, který háček je „z“.

## Co se děje uvnitř
Model má uvnitř miliony čísel, **vah**. Představ si pult s miliony táhel: jejich poloha rozhoduje, jestli z klikyháku vyjde
„k“, nebo „h“. Jeden krok učení:
1. Model přečte řádek: „Jan **K**orak, Kater**z**ina“.
2. Program to porovná se správným přepisem: „Jan **H**orak, Kater**ž**ina“.
3. Rozdíl převede na jedno číslo, **ztrátu**. Čím víc chyb a čím větší jistota v chybě, tím je vyšší.
4. U každého táhla spočítá, kterým směrem ho pohnout, aby ztráta klesla, a pohne jím o kousek.

Nikdo mu neřekne „smyčka nahoře znamená H“. Přijde na to sám tím, že se mu chyba opakovaně zmenší.

| pojem | co to je |
|---|---|
| dávka (batch) | kolik řádků projde, než se pohne táhly |
| epocha | jedno projití všech učících řádků |
| krok učení (learning rate) | jak moc se táhla pohnou; velký rozbije, co model uměl, malý učí věčně |
| rozjezd (warmup) | prvních pár dávek se jede opatrněji |
| ověřovací řádky | malá část stranou, měří se na ní po každé epoše |
| kontrolní řádky | strany, které model při učení nikdy neviděl; jen jejich výsledek platí |
| rozmnožení (augmentation) | obrázky se náhodně pokřiví, aby si model nepamatoval přesnou podobu |
| přeučení | model se řádky naučil nazpaměť: na nich je výborný, na nové straně slabší |

## Proč 95 % správných znaků nestačí
Jméno o sedmi písmenech je správně, jen když sedí všech sedm. Při 95 % na písmeno vyjde bez chyby asi 70 jmen ze sta.
Změřeno na českých křtech ze začátku 18. století, na stranách, které model neviděl:

| model | znaky | jména přesně | nejvýš 1 chyba |
|---|---|---|---|
| společný model, knihu neviděl | 84 % | 42 % | 71 % |
| tentýž po doučení na 9 300 řádcích od stejných písařů | 95 % | 77 % | 94 % |

Na další knize téže fary, kde psali jiní lidé, měl tentýž model přesně jen 35–59 % jmen u českých rukou a 73–87 % u čitelných
latinských. Naučené na jednom písaři se na druhého přenese jen zčásti.

## Učitel nesmí chybovat
Chyba v učícím řádku se zopakuje v celé knize. Častá past: přepis říká „**16.** Feb: Okržtieno ditě“, ale výřez číslo uřízl.
Model se tak učí psát, co nevidí. Přepis řádku má obsahovat jen to, co na obrázku opravdu je.

Učení neopraví špatně rozřezané řádky, uříznuté okraje, vybledlý inkoust ani jména, která jsou v knize jen jednou.

## Cvičení na pár minut
Potřebuješ prostředí s krakenem (instaluje ho postup z matriky-index), výchozí model `zaklad.safetensors` a dvě složky:
`ucici/` (asi 100 řádků) a `zkusebni/` (asi 30 řádků z **jiné** strany). Ke každému obrázku `0100L_12.png` patří správný
přepis `0100L_12.gt.txt`. `ucici.txt` a `zkusebni.txt` jsou seznamy celých cest k obrázkům, jedna na řádek.
Příkaz `ketos` spusť z prostředí s krakenem. Před učením nastav `TORCHDYNAMO_DISABLE=1`, jinak se dlouho překládá.

```
ketos test -m zaklad.safetensors -f path -e zkusebni.txt
ketos --threads 8 --workers 2 --precision bf16-mixed train -i zaklad.safetensors --resize union -f path -p 0.85 --augment --max-width 2048 -r 1e-4 --warmup 20 -q fixed -N 10 -B 4 -o vystup -t ucici.txt
cp vystup/best_*.safetensors nauceny.safetensors
ketos test -m nauceny.safetensors -f path -e zkusebni.txt
```

| část | význam |
|---|---|
| `-i` | z čeho se vychází; bez toho by se učilo od nuly |
| `--resize union` | přidá písmena, která model neznal, a stará nechá |
| `-p 0.85` | 85 řádků ze sta se učí, 15 ověřuje |
| `-r`, `--warmup` | krok učení a opatrný rozjezd |
| `-q fixed -N 10` | přesně 10 epoch |
| `-B 4` | po čtyřech řádcích |
| `--threads`, `--precision` | rychlost; bez toho se učí na jednom jádře |

Ve výpisu má ztráta klesat a přesnost růst. Když se několik epoch nemění, víc epoch nepomůže. Náš výsledek s menším modelem
(14 milionů vah, 100 řádků, 3 minuty na 16 jádrech bez grafické karty, 32 zkušebních řádků):

| | před | po |
|---|---|---|
| ztráta v 1. a 10. epoše | 8,3 | 3,7 |
| správné znaky na nové straně | 81,5 % | 92,6 % |
| správná slova na nové straně | 32 % | 69 % |
| správné znaky na učících řádcích | – | 96,1 % (proto se na nich neměří) |

Na zkoušku změň jednu věc a změř znovu: `-N 3`, `-N 40`, `-r 1e-2` nebo 25 řádků místo 100. Složku `vystup` předtím smaž.
