# Modely, učení a stupně kontroly

## Postup modelů se bere z matriky-index
Neopisujeme ho. Pokaždé načti aktuální znění: `git fetch upstream` a
`git show upstream/main:.claude/skills/cteni-knihy/SKILL.md`. Nový nebo lepší postup převezmi. U nás jinak:
- nic nestahuje (`ocr.py priprav <archiv>/<kniha> --bez-stazeni`) a na začátku se neptá, co chce člověk dělat sám,
- o souhlasu s odesláním rozhoduje náš skill.

**Který model:** podle písma a jazyka vyber podle toho návodu a podle `zkusenosti.md`. Vždy aspoň dva různé, ať je co porovnat.
U nové ruky nejdřív zkus modely, které už umí podobnou ruku. Naučené modely nemaž.

## Učení
- Učí se **písař s aspoň 20 stranami**. Neučí se ten, u kterého se základní modely shodnou tak, že návod říká „bez tréninku“.
- **Učící řádky potřebují největší jistotu**, model jejich chybu zopakuje v celé knize. Opus je přečte ze zvětšeného výřezu,
  Fable naslepo jen z obrázku. Porovnej znak po znaku i s velikostí písmen a tečkami. Rozdíl rozhodne výřez; sporný řádek
  se neučí. Kontrolní řádky stejně pečlivě, stojí na nich uváděná přesnost.
- Máme-li ověřené zápisy téže ruky, předvyplní řádky (`archy.py … --precteno`). Je to jen návrh ke kontrole.
- **Souběžně:** každý písař s `OMP_NUM_THREADS=4`, start po 8 s, na 16 jádrech tři. Víc až podle `zatez.py`.
- Nepomohlo-li učení, zkus jednou víc řádků nebo jiný model. Pak použij lepší z obou a jdi dál.

## Stupeň kontroly pro každého písaře
Přesnost na znak nestačí, rozhodují jména a data. Opus přečte naslepo 30 náhodných zápisů písaře a porovná je s modely.

| stupeň | kdy | co dělá Opus |
|---|---|---|
| **A** | jména a data má model ve vzorku správně aspoň v 95 % | sestaví zápisy ze strojového textu, na snímek se dívá u neshod modelů, neznámých jmen, dat a okrajů |
| **B** | něco mezi | projde jednou každý zápis: strojový text vedle výřezu, opraví ho |
| **C** | model čte špatně (jména pod 60 %), nebo má písař jen pár stran | čte sám z výřezu |

Hranice jsou výchozí odhad, upřesni je podle `zkusenosti.md`. **Druhé celé čtení Opusem se nedělá.** Místo něj jsou jména
proti sobě a zkouška naslepo. Najde-li zkouška víc než ojedinělou chybu ve jménech, datech nebo vsích, písař dostane přísnější stupeň.

**Shoda není důkaz.** Modely i Opus se pletou stejně: podobná písmena, opakované formule, zvyklé jméno místo neobvyklého. Model
naučený na chybném řádku navíc potvrdí chybu učitele.

## Práce Opusu
- Zadání vyplň ze `sablony/`: `zadani_kontroly.md` (stupeň A a B, i rozhodčí), `zadani_cteni.md` (stupeň C a vzorek),
  `zadani_zk.md` (zkouška naslepo). Nejdřív si sám prohlédni pár stran každé ruky a popiš do zadání její písmena, zkratky,
  formule, místa a podpisy. Co se neurčí předem, udělá každý agent jinak.
- Agent dostane úsek jedné ruky (25–35 dvoustran) a píše průběžně do svého souboru. Po pádu pokračuje za posledním zápisem.
- Opravy dělá skript se seznamem oprav, ať jde pustit znovu. Strojové čtení se nemění.
- Fable a Codex dostanou jen obrázek, ne naše čtení ani otázku, o které písmeno jde. Codexu dávky po 25, od nejnejistějších,
  nic mladšího než 1900. Nemá-li limit, přeskoč ho a zapiš to.

## Kontroly dat
Vyber, co má u pramene smysl: počet zápisů na stranu, pořadí a mezery v datech, věk proti datům, den křtu a narození, čísla domů
i v textu, u gruntů součty, splátky a návaznost držitelů. Oprava v údajích patří i do `text`.

**Stejná událost ve dvou pramenech:** kde máme druhý pramen, porovnej je. Věk při úmrtí a křest, svatba a křty dětí, úmrtí a nová
svatba vdovce, držitel a dům v gruntu proti matrice a soupisu. U cizích lidí stačí, co jde spárovat skriptem, u naší rodiny
projdi všechno. Rozpor = znovu na oba snímky. Sedí-li čtení a prameny si odporují, nech obě znění a u naší rodiny to zapiš mezi rozpory.
