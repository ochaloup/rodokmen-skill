# Rodinný web – stavba, nastavení, zveřejnění

Web je statický (Astro + vyhledávání Pagefind), data bere z `data/` přes `tools/export_web.py`.
Stránky: úvod (lákadlo, statistiky, zajímavosti, mapa, rody, vějíř), příběh, zajímavosti, rody, stránka rodu,
mapa (OpenStreetMap; název obce v bublině vede na stránku místa s časovou osou lidí a událostí v obci), vějíř přes celou obrazovku s hledáním, seznam předků, kalendář (kdo se v který den narodil, oženil nebo zemřel; bez žijících), zápisy (s výřezem, rámečkem, přepisem
a překladem), stránka osoby (s mapkou míst jejího života), rodiny, „Co hledáme“, výzkumný deník, hledání.
Na stránce Mapa je tlačítko **Přehrát v čase**: animace, kdo z přímých předků v kterém roce žil a kde. Roky a pobyty si
odhadne z dat (odhadnuté životy jsou světlejší), žijící vynechá. Ukáže se až od 5 předků s doloženým rokem a obcí a od dvou
obcí (`NEJMIN` v `src/lib/mapa_cas.js`). Když je někdo jinde, než má být, chybí mu u údaje rok nebo obec.

## Příkazy (ve složce `web/`)
| příkaz | co dělá |
|---|---|
| `npm install` | jednou na začátku (stáhne knihovny, ~1 minuta) |
| `npm run data` | převede data do webu (vždy po změně dat; `scripts/data.mjs` si sám najde funkční Python 3) |
| `npm run build` | sestaví web do `dist/` |
| `npm run nahled` | data + build + náhled na http://localhost:4321 (Ctrl+C ukončí) |
| `npm run dev` | vývojový režim při úpravách vzhledu |
| `npm run nasadit-cloudflare` | data + build + nahrání na Cloudflare (výchozí) + kontrola |
| `npm run nasadit` | data + build + nahrání na Netlify + kontrola |
| `npm run pripravit-apache` | data + build + brána `dist/.htaccess` pro běžný hosting s Apache (nahrání přes FTP dělá uživatel) |
| `npm run overit` | kontrola nasazeného webu bez přihlášení (rodinná otázka × ochrana týmu Netlify / stránka Cloudflare); jinde `-- --url https://…` |

Náhled spouštěj na pozadí a uživateli pošli odkaz. Vzhled si ověř sám (snímek obrazovky přes prohlížeč, je-li k dispozici).

## `data/web.json`
```json
{
 "nazev": "Rodokmen Novákových",
 "popis": "Popis pro vyhledávače a sdílení (web je ale noindex).",
 "zapati": "Dohledáno v digitalizovaných matrikách SOA Zámrsk (portál ARON)",
 "kontakt": {"jmeno": "Petrovi", "email": "petr@example.cz"},
 "prihlaseni": {"uvod": "Tenhle web je jen pro rodinu.", "otazka": "Jak se jmenoval pes u babičky v Holicích?", "odpoved": "Alík"},
 "uvod": {"nadpis": "Lákavý nadpis", "odstavce": ["2–3 věty, které chytí"], "foto": "klic_obrazku_ve_vyrezech", "foto_popis": "…"},
 "pribeh": {"menu": "Příběh Nováků", "rod": 8, "tlacitko": "Přečíst příběh Nováků"},
 "zajimavosti_na_uvodu": [{"nadpis": "Nejstarší předek", "text": "Kovář Jan, asi 1825."}]
}
```
- `kontakt.jmeno` je ve 3. pádě („Napište Petrovi na …“).
- **Přihlášení:** otázka, na kterou zná odpověď jen rodina (ne snadno dohledatelná na sociálních sítích).
  Odpověď se porovnává bez diakritiky a velkých písmen a musí obsahovat písmena nebo číslice z latinky (azbuka
  a samotné symboly nejdou). Na serveru i v cookie prohlížeče je jen její otisk (SHA-256),
  samotná odpověď se nikam neukládá. Krátkou nebo běžnou odpověď (jméno, obec) ale jde z otisku uhádnout zkoušením,
  proto ať ji uživatel nepoužívá jako heslo jinde. Bez odpovědi nasazení (`npm run nasadit-cloudflare`, `nasadit`, `deploy-caprover`)
  skončí chybou; otevřený web jen výslovně přes `"otevreny": true` v `prihlaseni`.
  Je to lehká ochrana proti náhodným návštěvníkům, ne bankovní zabezpečení – citlivé věci na web nepatří.
- `uvod.foto` = klíč obrázku ve `vyrezy/` (ulož přes `vyrez.py`).
- `pribeh`: `menu` a `tlacitko` pojmenuj podle hlavního rodu („Příběh Novákových“), `rod` = číslo rodu (8–15).
  Bez vyplněného `uvod` ukáže úvodní stránka aspoň název a `lead` příběhu. Viz `pribehy.md`.
- Šablona `web.json` je prázdná – název nastav hned, jak znáš příjmení výchozí osoby (`kontrola.py` hlásí zbytky ukázky).
- `puvodni_jmena`: `true` = jména osob na webu a ve vějíři v původních tvarech ze zápisů (pole `zap` v `osoby.py`,
  „Catharina Nowakin / Kateřina Nováková“). Výchozí je dnešní spisovná podoba; původní tvar je pak jen řádkem na stránce osoby.
- `vychozi_osoby`: rodokmen pro několik sourozenců, např. `{"jmena": ["Jana", "Petr", "Eva"], "kratce": "Jana a sourozenci"}` –
  střed vějíře ukáže všechna jména na dva řádky, Statistiky u nulté generace `kratce`. Bez něj jen výchozí osoba.
- `citlive_schvaleno`: seznam úryvků textu, které uživatel na webu schválil (např. `["oběsil se ve stodole"]`) –
  `kontrola.py` je pak nehlásí jako `CITLIVÉ`. Úryvek musí obsahovat hlášené slovo; když se text změní, hlásí se znovu.
- `mapa_bez_obce_schvaleno`: čísla doložených předků, u kterých obec v zápisu nejde určit (nečitelná, zaniklá) –
  `kontrola.py` je pak nehlásí mezi předky bez obce na mapě, např. `[370, 586]`.
- `mapa_daleko_schvaleno`: `kontrola.py` hlásí obec vzdálenou přes 40 km od ostatních obcí předka i jeho nejbližší rodiny
  (bývá to jiná ves stejného jména, kniha nebo příjmení). Ověř ji v zápisu; když tam opravdu žil, zapiš `["72 Olomouc"]`.
- `mapa_fary`: mapa ukazuje jen obce, kde osoba sama žila (ne panství, okres, kraj). S `true` přidá i obce uvedené jako „fara …“ (kde byl křest nebo
  sňatek).

## Stránky Statistiky a Domy
- `zapisy_bez_osoby_schvaleno`: klíče zápisů, které záměrně necituje žádná osoba (místní událost, jmenovec pro srovnání) –
  `kontrola.py` je pak nehlásí jako „necituje ho žádná osoba“.
- **Statistiky** (`/statistiky/`, `tools/statistiky.py`): povolání, věk dožití a při sňatku, měsíce svateb, generační
  odstup, místa narození, křestní jména, víra, zápisy podle druhu a archivu. Přepočítá se při každém `npm run data` i nasazení
  a vypíše, co se od minula změnilo. Počítá se jen z faktů přímých předků, i pravděpodobných (`nejspíš × …`, `1. × …`) –
  čím jednotnější zápis faktů (`* 12. 3. 1873 Obec čp. 5`, `× …`, `† …`, řemeslo samostatně), tím lepší čísla.
  Obec v přehledu míst odkazuje na stránku o obci (`data/stranky/`), jinak na její časovou osu; bez záznamu
  v `mista.json` nebo při nejednoznačném jménu zůstane bez odkazu.
- **Domy** (`/domy/`, `tools/domy_export.py`): mapa domů předků z výstupu skillu stare-adresy (viz `data.md` → `domy/`).
  Podklad ČÚZK (mapa / letecký snímek), domy shluknuté podle obcí, barva podle rodu, v okénku lidé, kteří v domě
  žili (přímí předci první, boční příbuzní s odkazem na kartičku u předka), výřez skici a jedna věta o jistotě polohy.
  Na stránkách osob a zápisů jsou odkazy na domy. Výřezy skic na veřejném webu jen s citací archivu (podmínky
  v návodu stare-adresy).

## Zveřejnění na Cloudflare (výchozí, zdarma)
Nasazování i přenos jsou zdarma bez limitu; brána běží před každým souborem a to se počítá do 100 000 požadavků denně
(stránka webu je asi 20–40 požadavků → tisíce zobrazení denně; po vyčerpání vrací web do půlnoci UTC chybu 429).
1. **Účet:** nemá-li uživatel účet Cloudflare, ať si ho **nejdřív** založí na dash.cloudflare.com (zdarma, stačí e-mail)
   a potvrdí e-mail z pošty – registrace se do dvou minut přihlášení nevejde. Až je v dashboardu přihlášený, pokračuj.
2. **Přihlášení:** spusť sám na pozadí `cd web && npx -y wrangler@4 login` – otevře prohlížeč. Řekni uživateli:
   „Otevře se stránka Cloudflare – klikni na **Allow**, máš na to asi 2 minuty.“ Ověření: `npx -y wrangler@4 whoami`.
   - **„Application authorization failed / Authentication error, please login“:** prohlížeč není u Cloudflare přihlášený
     (typicky hned po registraci, nebo jiné okno/anonymní okno). „Retry authorization“ nepomůže, když login mezitím
     vypršel. Ať se uživatel v tom prohlížeči přihlásí na dash.cloudflare.com, pak spusť `wrangler login` znovu
     (nový odkaz). Odkaz bez otevření prohlížeče: `npx -y wrangler@4 login --browser=false`.
   - „Timed out waiting for authorization code“ = vypršely 2 minuty, spusť login znovu.
3. **Adresa webu:** web poběží na `https://rodokmen.<název>.workers.dev` (`rodokmen` = název webu na účtu, `<název>` =
   subdoména účtu). Vymysli 2–3 názvy podle rodu (malá písmena
   bez diakritiky, pomlčky: `novakovi`, `novakovi-holice`, `rod-novaku`), ověř je
   `cd web && node scripts/nasadit_cloudflare.mjs --volno novakovi novakovi-holice rod-novaku` (ptá se DNS Cloudflare,
   adresu tím „nevyplašíš“) a uživateli nabídni jen volné. Vybraný zapiš do `data/web.json` jako
   `"cloudflare": {"nazev": "novakovi"}`. Název je subdoména celého účtu Cloudflare (založí se při prvním nasazení,
   změnit jde jen v administraci); kdyby byl přece obsazený, nasazení zkusí variantu s číslem a řekne ji.
   **Má-li uživatel účet Cloudflare už dřív**, použije se jeho stávající subdoména a název z `web.json` se nepoužije –
   adresu pak řekne až nasazení. Subdoména je na účtu jen jedna a přes API ji změnit nejde (jen v administraci).
   **Druhý rodokmen na stejném účtu** potřebuje jiný název webu, jinak by první web přepsal: zeptej se na něj (např.
   `rodokmen-dvorakovi`), zapiš `"cloudflare": {"web": "rodokmen-dvorakovi"}` a ukaž celou adresu
   `https://rodokmen-dvorakovi.<subdoména>.workers.dev`. Nasazení to samo hlídá: když web s tím názvem na účtu už je
   a z téhle složky se ještě nenasazoval, skončí s radou (tentýž projekt z jiného počítače: `node scripts/nasadit_cloudflare.mjs --prepsat`).
4. **Nasazení:** `cd web && npm run nasadit-cloudflare` (spusť sám). Vypíše adresu a sám spustí kontrolu
   `scripts/overit.mjs`. U nové adresy kontrola počká, až se rozšíří (pár minut); když ji počítač ještě nezná, řekne to
   a skončí bez chyby – pak ověř později `npm run overit`. Do té doby adresu v prohlížeči neotvírej: počítač nebo
   router by si zapamatoval, že neexistuje, a až 30 minut by ji neviděl (jinde, třeba v telefonu na mobilních datech,
   web už jede). Řekni to uživateli, ať se nelekne.
5. Ověř i sám v anonymním okně: rodinná otázka, po správné odpovědi web.
   Bránu (`web/cloudflare/worker.js`) a `web/wrangler.jsonc` vyrábí export – ručně neupravovat. Brána musí běžet
   před každým souborem (`run_worker_first`), jinak by šly stránky a fotky stáhnout bez přihlášení.
Další aktualizace = jen `npm run nasadit-cloudflare`.
**Limit 20 000 souborů** (Cloudflare zdarma; 25 MiB na soubor): `scripts/sloucit.mjs` proto před nahráním sloučí úryvky
hledání a stránky zápisů do balíků a brána z nich vydá jen žádaný kus. Adresy se nemění. V náhledu a na jiném hostingu
zůstávají soubory zvlášť. Dlouhou stránku (deník) dává `scripts/hledani.mjs` do hledání po částech (`<Base hledani="casti">`),
stránku, která do hledání nepatří, vynechá `hledani="ne"`.

**Pasti:**
- „You need to verify your email address to use Workers“ (403) u nového účtu: Cloudflare chce ověřený e-mail – ověření
  v dashboardu (pruh nahoře / My Profile), potvrdit odkaz v poště, nasadit znovu (subdoména už zůstane založená).
- Safari s blokátorem obsahu ukáže místo ověřovací stránky Cloudflare prázdnou stránku 403 – zkus jiný prohlížeč
  (kontrola to pozná).
- Nepoužívej `wrangler pages project create/deploy` ani „Import a repository“ v administraci – založí jiný typ projektu,
  případně sám přepíše `astro.config`/`package.json`. Nasazuj jen přes `npm run nasadit-cloudflare`.
- V cloudovém prostředí (claude.ai), kde se přihlášení přes prohlížeč nevrátí do terminálu, použij Netlify (`login --request`).

## Zveřejnění na Netlify (druhá možnost)
Pro uživatele, kteří už web na Netlify mají. Bezplatný účet vystačí jen na asi 20 nasazení měsíčně (viz kredity níže).
1. Uživatel si založí účet na netlify.com (stačí přihlášení přes Google/GitHub) – udělá sám.
2. Přihlášení CLI (otevře prohlížeč) – dej uživateli: `! cd web && npx -y netlify-cli@latest login`.
   Když `!` nejde (cloudové prostředí): `npx -y netlify-cli@latest login --request "Rodokmen"` vypíše odkaz a číslo
   lístku – uživatel odkaz otevře a schválí, pak `npx -y netlify-cli@latest login --check <lístek>`.
3. Založení webu a propojení složky (interaktivní, jednou) – dej uživateli:
   `! cd web && npx -y netlify-cli@latest sites:create` (zvolí tým a název → adresa `https://<název>.netlify.app`),
   případně `npx netlify-cli link`, pokud web už existuje. Je-li uživatel už přihlášený, jde web založit i bez dotazů
   (můžeš spustit sám): `cd web && npx -y netlify-cli@latest sites:create --name <název> --account-slug <tým>`.
   **Windows:** když `!` běží ve Windows PowerShellu 5.1 (`&&` tam nefunguje a `npx` blokuje Execution Policy), ať uživatel
   otevře PowerShell 7 nebo Příkazový řádek, přejde do složky `web` a spustí `npx -y netlify-cli@latest login` (a `sites:create`).
   **Nový web bývá „Private“ (ochrana týmu)** – rodina by místo rodinné otázky viděla přihlášení k Netlify a majitel to
   nepozná (je přihlášený). Řekni to uživateli předem; kontrola po nasazení (krok 4) ji pozná. Vypni ji se souhlasem uživatele:
   `npx -y netlify-cli@latest api updateSite --data '{"site_id":"<siteId z web/.netlify/state.json>","body":{"sso_login":false}}'`
   (v administraci: Project configuration → Access & security → Visitor access → Project visibility → Edit visibility → Public).
4. Nasazení: `cd web && npm run nasadit` (můžeš spustit sám; vypíše adresu webu). Na konci se sama spustí kontrola
   `scripts/overit.mjs` (ručně `npm run overit`): otevře web bez přihlášení a pozná rodinnou otázku, ochranu týmu Netlify
   (vypíše, jak ji vypnout) i web bez brány. Skončí-li chybou, oprav to a spusť `npm run overit` znovu.
5. Ověř i sám: otevři adresu **v anonymním okně** → rodinná otázka, po správné odpovědi web.
   Přihlášení zajišťuje Netlify Edge Function `web/netlify/edge-functions/brana.js` (generuje ji export).
Další aktualizace = jen `npm run nasadit`. Tarif zdarma má měsíční kredity a každé nasazení je spotřebovává –
nenasazuj po každé drobné změně, ale až na požádání uživatele (třeba po skončení kola hledání). Vlastní doménu lze nastavit v administraci Netlify.

**Kredity Netlify (bezplatný účet):** 300 kreditů měsíčně, nepřevádějí se. Každé nasazení stojí 15 (nepovedené nic),
1 GB přenosu 20 → asi 20 nasazení měsíčně, nebo méně, když rodina stahuje velké výřezy ze `zdroje/`. Po vyčerpání
Netlify nasazování pozastaví a `npm run nasadit` skončí „Forbidden“ – to jsou vyčerpané kredity, ne chyba webu
(stav kreditů je v administraci Netlify). Proto nasazuj na pokyn uživatele nebo jednou na konci sezení, mezitím jen
náhled. Řekni to uživateli hned při prvním zveřejnění.

**Pozor:** „Netlify Drop“ (přetažení složky v prohlížeči) neumí Edge Functions → web by byl bez přihlášení. Nepoužívat.

## Náhled v Claude desktop
Projekt má `.claude/launch.json` – náhled webu v Claude desktop spustí `npm --prefix web run dev` (port 4321). Data se
předtím musí vyexportovat (`cd web && npm run data`). Když náhled nenaběhne (třeba na Windows, kde je `npm` jako `npm.cmd`),
zkus v `launch.json` `"runtimeExecutable": "node"` a `"runtimeArgs": ["web/node_modules/astro/bin/astro.mjs", "dev", "--root", "web"]`
(Astro 7 má spouštěč `astro.mjs`, ne `astro.js`). Server běží jen na tomto počítači – nepřidávej `--host`.

## Vlastní server (pokročilé)
- **Běžný hosting s Apache** (webhosting přes FTP/SFTP, NAS Synology Web Station): `cd web && npm run pripravit-apache`
  sestaví web a do `dist/` přidá bránu `.htaccess` (rodinná otázka jako na Cloudflare). Uživatel nahraje **celý obsah
  `dist/` i se skrytým `.htaccess`** do kořene domény nebo subdomény (ne do podsložky); v některých FTP programech je
  potřeba zapnout zobrazení skrytých souborů. Brána potřebuje `mod_rewrite` a povolený `.htaccess` – bez nich hosting
  vrátí chybu 500, web otevřený nebude. **Po každém nahrání** spusť `npm run overit -- --url https://…`: když hosting
  `.htaccess` ignoruje, je web otevřený všem a kontrola to ohlásí. Jiný server bez Apache (statický hosting bez
  `.htaccess`, nginx bez Dockeru) bránu nemá – web se žijícími tam nenahrávej; nabídni Cloudflare, Netlify nebo Docker.
- Docker: `web/Dockerfile` (build Astro → nginx s `nginx.conf` z `nginx.sablona.conf`). Před buildem image vždy `npm run data`.
  Bez Node.js na počítači: `python3 -I tools/export_web.py --nasazeni`, pak `docker build` ve `web/` (Astro se sestaví v image).
- Přestavba nechává na disku starý image bez tagu (stovky MB). Po `docker build` smaž jen starý image tohoto webu:
  ```
  OLD=$(docker images -q rodokmen-web:latest); docker build -t rodokmen-web .
  docker rm -f rodokmen-web; docker run -d --name rodokmen-web --restart unless-stopped -p 8080:80 rodokmen-web
  [ -n "$OLD" ] && [ "$OLD" != "$(docker images -q rodokmen-web:latest)" ] && docker image rm "$OLD"
  ```
  `docker system/image/builder prune` nepoužívej – platí pro celý server a smaže i věci jiných projektů.
- Web počítá s během v kořeni domény (odkazy, cookie přihlášení i hledání od `/`) – za reverse proxy mu dej
  subdoménu (`rodokmen.server.cz`), ne podadresář (`server.cz/rodokmen/`).
- **Jen přes https** (reverse proxy s Let's Encrypt, DSM, CapRover to umí): přihlašovací stránka počítá otisk odpovědi
  v prohlížeči a ten to přes obyčejné http (mimo localhost) nedovolí – přihlášení by nefungovalo.
- CapRover: `npm run deploy-caprover` (vyžaduje nainstalovaný a přihlášený `caprover` CLI).

## Další stránky (volitelné)
- **Samostatné stránky:** `data/stranky/<adresa>.md` → `/stranka/<adresa>/` (vzpomínky, přepis rodinné knihy, historie
  obce). Hlavička: `title`, `lead`, `zpet` (seznam `[url, popis]` pro drobečkovou navigaci) a `trasy` (mapa cest:
  `[{jmeno, barva, body: [{lat, lon, nazev, popis}]}]`). Obrázky do `dokumenty/stranky/<adresa>/` → na web se zkopírují samy.
  Odkazy na ně z osob a rodů: `web.json` → `stranky_k_osobam` (`{"<číslo>": [[url, popis]]}`), `stranky_k_rodum`
  (`{"<slug rodu>": [[url, popis]]}`); v Dokumentech `stranky_v_dokumentech` (`[[url, popis]]`) a u sady
  `stranky_k_sadam` (`{"<sada>": "<adresa>"}`).
- **Stránky domů a gruntů:** historie jednoho domu je samostatná stránka se značkou za hlavičkou `<!-- dum: Holic | 5 -->`
  (začátek jména vsi, aby sedl i skloněný, a čísla popisná; víc čísel čárkou). Export pak sám před `## Prameny` vloží tabulku všech zápisů,
  které dům jmenují („Holice čp. 5“), a stránku přidá na rozcestník `/grunty/` (první obrázek stránky, rod podle
  `stranky_k_rodum`). Odkaz na rozcestník je na úvodu a u mapy. Vyprávění se samo nepřepíše: po dopsání textu spusť
  `tools/grunty.py otisk <stránka>`; změní-li se pak zápisy o domě nebo osoby odkázané v `stranky_k_osobam`, export vypíše POZOR.
  Co v textu chybí, ukáže `tools/grunty.py zapisy <stránka>` (hvězdička), pak text doplň a otisk obnov.
- **Dokumenty:** položky `data/dokumenty.json` s polem `"sada"` (např. „Rodokmen od strýce“) se na stránce `/dokumenty/`
  seskupí; menu „Dokumenty“ se ukáže, jakmile je nějaký dokument.
- **Malované stromy:** karty v `data/strom_*.json` (přímá linie: `generace` s `muz`/`zena` a `dite`; vývod:
  `"typ": "vyvod"` a `osoby` podle čísel), `pozadi` = obrázek stromu v `dokumenty/stromy/`, znaky obcí
  v `dokumenty/stromy/erby/erby.json`. Kreslí `tools/stromy.sh` (potřebuje Inkscape, písmo Linux Libertine a ImageMagick)
  do `web/public/stromy/`. Na web: `web.json` → `"stromy": [{"soubor": "strom_linie_novaku", "nazev": "…", "popis": "…"}]`;
  video ke stromu: `"video": {"soubor": "…", "nazev": "…", "popis": "…"}` (`.mp4` a obrázek `.jpg` tamtéž)
  (a případně `"stromy_poznamka"` s licencemi znaků). Karty se píšou ručně – po změně dat zkontroluj, že sedí jména a roky.
- **Obce:** každá obec z mapy má stránku `/misto/<obec>/` s časovou osou lidí a událostí (bez položky v menu); přehled
  `/mista/` je odkazovaný z úvodu a mapy, obce rodu jsou na stránce rodu, obce osoby na stránce osoby.
- **Obrázky a mapy v dobrém rozlišení:** cílem je kolem **4000 × 4000 bodů na celý obrázek** – to stačí; kde to nejde,
  vezmi nejvyšší dostupné. Větší je zbytečně těžké pro soubor i web (z většího slepení zmenši). Fotky a skeny stahuj
  jako soubor, ne náhled (z Commons soubor). **Zdroj u obrázku i faktu dej jako odkaz** přímo na stránku zdroje
  (soubor na Commons, snímek v archivu, článek), ne jen název – čtenář ho ověří jedním klikem. Kde jde jen snímek obrazovky (např. archivní mapy ČÚZK), nesnímej zdálky:
  přibliž tak, aby byla čísla domů čitelná, nasnímej překrývající se díly (okno např. 3000×2000, posun o známý počet
  bodů, ovládací prvky skryj, překryv aspoň ~400 bodů) a slep je `python3 -I tools/slep_mapu.py dily.json mapa.png` – díly
  zarovná podle obsahu (tažení myší v prohlížeči map posun nedodrží přesně); švy zkontroluj. Na stránce ji dej do
  `<div class="mapa-cela"><figure>…</figure></div>` (přes celou šířku textu). Na stránku dej jednu celou mapu obce, ne výřezy vedle sebe. Čistou
  slepenou mapu ulož do `dokumenty/` a kroužky a popisky domů kresli až do kopie – styl značek se pak dá změnit.
  Klik na obrázek ho na webu ukáže velký v okně nad stránkou (druhý klik = skutečná velikost).
- **Rodinný strom** `/strom/`: předci a příbuzní ze `SIDE` s polem `vztah` (`data.md`). Přepínač „V čase“ (`/strom/?pohled=cas`) kreslí
  životy jako pruhy a za ně dějiny z `data/historie.json` (uprav nebo doplň vlastní; `mista` omezí událost na obce z `mista.json`).
  Totéž dává na stránce osoby „Co zažil/a“. Roky čte `tools/strom_cas.py` z pole `y`; „doložen 1713–1728“ nebere jako narození a úmrtí.
  Rozpory hlásí `kontrola.py`; prověřený případ odškrtni u osoby `overeno={"cas": "proč platí"}`.
- **Dvě časové osy, každá k něčemu jinému, nech obě:** osa na stránce obce (a „Přehrát v čase“ na mapě) ukazuje, **kdo z rodiny v místě kdy
  byl**; pohled „V čase“ u stromu ukazuje **celé životy vybrané rodiny vedle sebe a dějiny kolem nich**. Strom je na webu jen jeden, `/strom/`.
- **Otázky pro pamětníky** na stránce „Co hledáme“ (volitelné): zkopíruj `reference/otazky_vypraveni.md` do `data/otazky_vypraveni.md`
  a s uživatelem uprav. Bez souboru se oddíl neukáže. Žádná jména žijících.
- **Vějíř k tisku** `/vejir/tisk/`: PDF na 4 listy A3, jedno se všemi generacemi, u větších rodokmenů i druhé s větším písmem. Vyrobí
  ho `npm run tisk`, které je součástí každého nasazení, takže odpovídá vějíři na webu. Potřebuje knihovnu reportlab (Vějíř jako plakát);
  bez ní nebo pod 6 generací se odkaz na webu neukáže.
- **Vějíř** na webu kreslí až 13 generací (11.–13. v tenkých prstencích, čitelné po přiblížení).

## Úpravy vzhledu
Styly `web/src/styles/global.css` (barvy v `:root`), rozložení `web/src/layouts/Base.astro`, stránky `web/src/pages/`.
Barvy rodů jsou v `tools/export_web.py` (`LINE_COLORS`) a `tools/fan_chart.py` (`BASE`). Upravuj jen na přání uživatele
a po úpravě zkontroluj web na mobilu i počítači.

## Vějíř na webu – plynulý posun a přibližování
Stránka `/vejir/` je jedno SVG; u velkého vějíře (stovky jmen) by se při posunu a přibližování sekalo. Proto má
hardwarovou akceleraci jako mapové aplikace (`web/src/lib/fanview.ts`, výpočty a testy v `fanmath.ts`): během pohybu
grafická karta posouvá připravený obraz, po zastavení se dokreslí ostrý výřez v rozlišení obrazovky.
- Výchozí `auto`: zapne se jen u velkých vějířů (od `AUTO_MIN_TEXTS` textů), malý vějíř (5–7 generací) jede bez ní.
- Vynutit: `data/web.json` → `"vejir": { "akcelerace": true }` nebo `false`, pak `npm run data && npm run build`.
- Vyzkoušet bez přestavění webu: adresa `/vejir/?akcelerace=1`, `=0` nebo `=auto`.
- Testy výpočtů: ve `web/` `npm test`.

## Vějíř jako plakát
`python3 -I tools/fan_chart.py vystupy/` → SVG a HTML (a PNG, je-li nainstalovaný Google Chrome, na Windows i Microsoft Edge) k tisku.
Stačí do 6 generací; u většího rodokmenu je písmo na okraji nečitelné.

**Velký rodokmen na 4 listy A3** (slepí se do A1): `tools/vejir_tisk.py <složka>`. Úhel dělí jen mezi známé předky, kreslí
ovál přes celý papír a jméno na konci linie posune ven, kde je místo. Pak hledá co největší společné písmo.
1. Knihovna reportlab, jednou: `python3 -m venv pracovni/venv_tisk`, `pracovni/venv_tisk/bin/pip install reportlab`. Nástroj pak
   spouštěj `pracovni/venv_tisk/bin/python -I tools/vejir_tisk.py …` (Windows `pracovni/venv_tisk/Scripts/python`).
2. Zeptej se, jestli bude viset naležato (výchozí), nebo na výšku (`--na-vysku`), a jestli chce všechny předky, nebo větší písmo.
   Nástroj vypíše velikost písma po generacích: pod 5 bodů se čte jen zblízka, na zeď omez generace (`--generace 10`).
3. Prohlédni si celek i výřez okraje z PNG, než soubory předáš.
4. Uživateli řekni: tisk na 100 % (ne „přizpůsobit stránce“), listy zleva doprava a shora dolů, překryv 10 mm, šedé rysky =
   kde horní list oříznout, nejdřív jeden list na zkoušku. Do tiskárny `vejir_A1.pdf`. Na plakátu jsou i žijící (`soukromi.md`).

## Aktualizace staršího projektu
Znovu spusť `python3 -I SKILL_DIR/tools/novy_projekt.py <složka projektu>`. Data (`data/`, výřezy) zůstanou. Projekt má
v `.skill_sablona/` kopii šablony `web/` a `tools/`, ze které vznikl (commitovat s projektem), a skript podle ní rozhodne
o každém souboru a vypíše seznam:
- **Přepsáno**: soubor projekt neupravoval, nahradila ho nová verze.
- **Ponecháno**: vlastní úprava, šablona se nezměnila.
- **Sloučeno**: změnila se úprava i šablona, každá jinde; `git merge-file` je spojil. Ověř, že soubor dává smysl.
- **Ke kontrole**: úprava i šablona změnily stejná místa, chybí `git`, soubor přidal projekt i nová šablona, nebo ho
  projekt smazal a šablona změnila. Soubor zůstal, jak byl; nová verze je v `pracovni/zaloha_<datum>/nova_sablona/`
  (u konfliktu sloučení, kdy je `git`, vedle i návrh se značkami `<<<<<<<` jako `.konflikt`). Převezmi změny šablony
  ručně a pak spusť `python3 -I SKILL_DIR/tools/novy_projekt.py <složka projektu> --vyreseno web/src/…` (volbu lze
  opakovat). Jako základ uloží přesně ten návrh, který je v záloze (zapamatovaný v `.skill_sablona/cekajici.json`),
  takže pozdější změny šablony přijdou při další aktualizaci; soubor v projektu nezmění. Bez záznamu uloží aktuální
  verzi šablony a řekne to. Do té doby se soubor hlásí při každé aktualizaci. Do ke kontrole patří i složka na místě
  souboru (nebo naopak) a na Windows a macOS cesty, které se liší jen velikostí písmen; ty skript nezmění.
- **Smazáno v projektu**: soubor projekt smazal a šablona ho nezměnila, zůstane smazaný.
- **Šablona už nemá**: soubor zůstal (skript nic nemaže) a hlásí se při každé aktualizaci. Zkontroluj, jestli ho web
  ještě potřebuje; případně ho smaž ručně a spusť `--vyreseno` s jeho cestou.
- **Přepsáno, původní verze v záloze**: projekt ze starší verze bez `.skill_sablona/`. Upravené soubory nahradila nová
  verze a původní jsou v `pracovni/zaloha_<datum>/puvodni/`; vlastní úpravy z nich převezmi (porovnej soubory).

Složka `pracovni/` smí být odkaz na jiný disk (kvůli místu), zálohy se zapíšou tam.
Odkaz (symlink, junction) ve `web/`, `tools/`, `.skill_sablona/` nebo uvnitř `pracovni/`, který vede mimo projekt, a odkaz
nebo složku na místě zálohy skript odmítne s hláškou POZOR a soubory za nimi přeskočí (bez zálohy nic nepřepíše).

`web/package-lock.json` (mění ho `npm install`) se neslučuje: změnila-li ho šablona, vezme se nový a starý jde do zálohy.

**Po aktualizaci projdi výpis s uživatelem** (skript řeší jen mechanické případy):
1. **Ke kontrole:** porovnej, co změnila šablona (`.skill_sablona/<soubor>` proti `nova_sablona/<soubor>` v záloze)
   a co projekt (`.skill_sablona/<soubor>` proti souboru v projektu). Uživateli řekni jednou dvěma větami, co je nového
   a co je jeho úprava, navrhni sloučení a po souhlasu ho udělej a spusť `--vyreseno`.
2. **Přepsáno, původní verze v záloze:** porovnej `puvodni/<soubor>` s novou verzí. Jsou-li v ní vlastní úpravy
   (ne jen starší stav šablony), nabídni jejich převzetí do nové verze.
3. **Sloučeno:** prohlédni výsledek (`git diff`), jestli dává smysl.
4. Ve `web/` `npm install`, `npm run data` a `npm run build`, pak `python3 -I tools/kontrola.py`.
Starou šablonu přihlášení `export_web.py` odmítne s výzvou k aktualizaci.
