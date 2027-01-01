---
name: nasad
description: Nasazení rodinného webu rodokmenu od začátku do konce. Počká, až doběhne rozdělané kolo smyčky, zkontroluje data a opraví upozornění, uklidí STAV.md, sestaví web, nasadí ho, ověří a odešle projekt na GitHub. Spustit jen na výslovný pokyn uživatele – „/nasad“, „/nasaď“, „nasaď web“, „nasaď rodokmen“; nikdy sám od sebe ani ze smyčky.
---

# Nasazení webu

Spuštění tohoto skillu je výslovný pokyn k **jednomu** nasazení a k **jednomu** `git push` projektu. Nic dalšího nepovoluje.
Pracuje se v kořeni projektu rodokmenu. Kam a odkud se nasazuje, říká `data/STAV.md` (oddíl „Web“) a `CLAUDE.md`
projektu; mají přednost před tímto návodem. Příkazy webu: skill `rodokmen`, `reference/web.md`.

Kroky jdou po řadě. Selže-li krok a nejde opravit, nenasazuj a řekni proč.

## 1. Počkat na smyčku
Smyčka sama nekončí, proto se čeká na konec **kola**, ne celé smyčky. Může běžet i na jiném počítači.
1. `git fetch`, `git status`, `git log -5 --format="%h %ad %s" origin/main`, `ListAgents` a „Smyčka“ ve `STAV.md`.
2. Kolo je rozdělané, když platí aspoň jedno:
   - poslední commit kola nemá za sebou kontrolu („N. kolo … čeká na kontrolu“, chybí „N. kolo zkontrolováno“),
   - v projektu jsou necommitnuté změny, které jsi neudělal,
   - v této relaci běží pomocník kola.
3. Rozdělané kolo:
   - smyčka v **této** relaci: dokonči kolo i s kontrolou zápisů a další nespouštěj, dokud není nasazeno,
   - jiná relace na tomto počítači: přes `SendMessage` ji popros, ať po kole počká na zprávu o konci nasazení,
   - jiný počítač: každých 5 minut `git fetch` (Monitor, ne čekání v popředí), dokud nepřijde commit s kontrolou.
4. Po 90 minutách bez nového commitu se zeptej uživatele, jestli nasadit poslední zkontrolovaný stav.
   Cizí necommitnuté změny nikdy necommituj, neodkládej ani nezahazuj.
5. `git pull --rebase`. Konflikt v datech řeš ručně, nic nepřepisuj.

## 2. Data
1. `python3 -I tools/kontrola.py`, a má-li projekt `tools/pribehy.py`, i `python3 -I tools/pribehy.py stav`. Má-li `tools/grunty.py`, i `python3 -I tools/grunty.py stav`:
   hlášenou stránku domu doplň podle nových zápisů, pak obnov otisk.
2. Každé hlášení zkus opravit podle pramene: přečti citovaný zápis, výřez nebo deník a oprav údaj, odkaz či příběh.
   - Upozornění neumlčuj: do `overeno` a `…_schvaleno` jen případ, který jsi opravdu prověřil, s důvodem.
   - Příběh nejdřív porovnej s daty, teprve pak zapiš otisk.
   - Co z pramenů rozhodnout nejde, nech být a zapiš do `TODO.md`.
3. Spusť kontrolu znovu. **CHYBA nasazení zastaví.** Zbylé upozornění ne, ale patří do závěrečné zprávy.
4. Opravy zapiš do deníku a commitni. Přidávej jen soubory, které jsi měnil, ne `git add -A`.

## 3. STAV.md
1. Porovnej `STAV.md` se skutečností: poslední kolo, „Navázat“, otevřené PR, verze skillu, datum nasazení.
2. Hotové a zastaralé odstavce přesuň **doslova** do `data/STAV_archiv.md`. Co je ještě otevřené, zůstává.
3. Má-li projekt `tools/plan_archiv.py`, spusť ho (přesune hotové položky plánu).
4. Ověř, že se nic neztratilo: každý smazaný řádek `STAV.md` je v archivu, nebo má v `STAV.md` novější znění. Commit.

## 4. Sestavit
1. Je-li ve `STAV.md` uvedená trvalá kopie pro nasazení, sestavuj v ní: `git checkout --detach main` a dál její `web/`.
   Má-li vlastní změny, nejdřív zjisti jaké. Když kopie na tomto počítači není, sestavuj ve `web/` projektu.
2. Kroky skriptu `nasadit-cloudflare` z `web/package.json` spouštěj **po jednom**, bez posledního (nahrání):
   příprava dat s `--nasazeni`, vějíř k tisku, build, případně sloučení do balíků. Přečti celý výstup každého kroku.
   Příprava dat přepočítá i Statistiky: najdi řádek „statistiky proti minule“. Přibyli-li předci nebo zápisy a hlásí
   „beze změny“, zjisti proč. Ručně psané počty v textech (`zajimavosti.md`, `web.json`) oprav, nebo k nim napiš datum.
3. POZOR nebo mrtvý odkaz: oprav v projektu, commitni, aktualizuj kopii a sestav znovu.
4. Obrázky a soubory stránek (obce, příběhy, podcasty) musí být na webu i v gitu:
   - `POZOR: chybí soubor /stranky/…`: hledej ho ve `web/public/stranky/` a `dokumenty/` projektu i kopie pro nasazení,
     v `pracovni/` a v `git log --all -- <cesta>`, vrať ho do `dokumenty/stranky/<stránka>/` a commitni. Odkaz ze stránky
     sám neodebírej. Nenajde-li se, zapiš ho do `TODO.md` a vyjmenuj v závěrečné zprávě; nasazení to nezastaví.
   - `git ls-files --others dokumenty/stranky` musí být prázdné. Soubor jen na tomto počítači by na webu
     nasazeném odjinud chyběl: commitni ho, je-li tvůj nebo ho stránka používá.
5. `find dist -type f` nesmí mít víc než 20 000 souborů (limit Cloudflare zdarma).

## 5. Nasadit a ověřit
1. Poslední krok skriptu: `node scripts/nasadit_cloudflare.mjs`. Web na Netlify: `npm run nasadit`.
   - Skript odmítne, že web na účtu už je: nasazuje se z nového počítače. `--prepsat` použij jen tehdy, když název webu
     ve `web/wrangler.jsonc` odpovídá adrese ve `STAV.md`. Jinak se zeptej.
   - Nejsi přihlášený: ať uživatel spustí `! npx -y wrangler@4 login`, pak pokračuj.
2. Nahrání samo spustí `scripts/overit.mjs`. Musí skončit „V pořádku“ – bez přihlášení se ukáže jen rodinná otázka,
   i na vnitřních stránkách. Řekne-li „přeskočena“ nebo „šíří se“, spusť za pár minut `npm run overit`.
3. Web se otevírá bez rodinné otázky: řekni to uživateli hned a první, jsou v něm údaje o rodině.
4. Zapiš si adresu a číslo verze (Version ID) z výstupu.

## 6. Zapsat a odeslat
1. `STAV.md`, oddíl „Web“: datum, verze, commit, počet souborů. Přepiš starý údaj, nepřidávej nový odstavec. Řádek do deníku.
2. Commit, `git pull --rebase`, `git push`. **Nikdy force push.** Ověř, že `git status -sb` nehlásí „ahead“.
3. Čeká-li smyčka, dej jí vědět, že může pokračovat. Smyčku v této relaci znovu rozjeď.

## Závěrečná zpráva
Krátce: adresa a verze, výsledek ověření, co se změnilo ve Statistikách, co se opravilo, která upozornění zůstala a proč, co se přesunulo do archivu.
Přišla-li během nasazení další kola, řekni, že na webu ještě nejsou.
