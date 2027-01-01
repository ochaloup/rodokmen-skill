#!/usr/bin/env python3
"""Kontrola konzistence dat rodokmenu. Spouštějte po každé větší změně a před stavbou webu.

Použití: kontrola.py [--vse]
Vypíše CHYBY (rozbijí web nebo jsou věcně špatně) a UPOZORNĚNÍ (něco chybí, doplnit); dlouhý výčet v jednom
upozornění zkrátí, --vse ho vypíše celý.
Hlídá i časovou návaznost narození, sňatků a úmrtí (pravidla v tools/chronologie.py, stejná jako na webu).
Návratový kód 1, pokud jsou chyby.
"""
import ast, datetime, difflib, json, math, os, re, sys, unicodedata
if sys.argv[1:2] in (["-h"], ["--help"]):   # nápověda místo pádu
    sys.exit(__doc__.strip())
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8 (cp1250 neumí třeba „→“)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -I nepřidává složku skriptu do cesty
try:
    import chronologie  # noqa: E402 – pravidla časové návaznosti (tools/chronologie.py)
except ImportError:   # projekt bez tools/chronologie.py: časová návaznost se nehlídá
    chronologie = None
try:
    import strom_cas  # noqa: E402 – roky příbuzných ve stromu a na časové ose (tools/strom_cas.py)
except ImportError:
    strom_cas = None

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:   # stejná pravidla jako mapa na webu
    from export_web import vlastni_text, vlastni_zminka, zil_v
except Exception:   # noqa: BLE001 – starší nebo místně upravený export_web.py (i s chybou při načtení): obce ze všech údajů jako dřív
    def vlastni_text(fakty, muz): return " ".join(fakty)   # noqa: E704
    def zil_v(text, rx, fary=False): return bool(rx.search(text))   # noqa: E704
    def vlastni_zminka(rx, fact): return bool(rx.search(fact))   # noqa: E704

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")


def jload(name, default):
    p = os.path.join(DATA, name)
    return json.load(open(p, encoding="utf-8-sig")) if os.path.exists(p) else default


DATUM_TOKEN = re.compile(r"^(?:asi|≈\S*|cca|kolem|před|po|mezi|od|a|do|[\d./–?-]+,?|(?:leden|ledna|únor|února|březen|"
                         r"března|duben|dubna|květen|května|červen|června|červenec|července|srpen|srpna|září|říjen|"
                         r"října|listopad|listopadu|prosinec|prosince),?)$")
PREDLOZKY = {"nad", "pod", "u", "v", "ve", "na", "při", "za", "pri", "an", "der", "bei", "im", "am", "ob", "in"}
_SLOVO = "[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽÄÖÜ][a-záčďéěíňóřšťúůýžäöüß]+"
OBEC_RE = re.compile(rf"(?:\b(?i:v|ve|z|ze|na|u)\s+|[*†×]\s*[\d.\s]*\d\s+)"
                     rf"((?:{_SLOVO[:-1]}*(?:[áéíý]|[éíý]m|[ýí]ch|ého|ou)\s+)?{_SLOVO})")   # „Nové Vsi“, „Vysokém Mýtě“


def slova_obce(fakty):
    """Slova z faktů, která vypadají jako obec (po „v/z/na/u“ nebo po datu u */†/×): ukáže, jestli chybí obec, nebo tvar."""
    return list(dict.fromkeys(OBEC_RE.findall(" ".join(fakty))))[:4]


# Křestní jména, u kterých koncovka -a/-e neurčí pohlaví: mužská na -a, ženská bez -a/-e a jména mužská i ženská.
JMENA_MUZ = {"Ilja", "Kuba", "Honza", "Jura", "Míla", "Jirka", "Sáva", "Toma", "Ota", "Franta", "Jarda", "Fanda", "Tonda",
             "Vilda", "Uwe", "Luka", "Barnaba", "Kosma"}
JMENA_ZENA = {"Elisabeth", "Elisabet", "Agnes", "Ruth", "Gertrud", "Edith", "Judith", "Judit", "Miriam", "Ingrid", "Dagmar",
              "Carmen", "Margareth", "Margit", "Hedwig", "Theres", "Hildegard", "Karin", "Ester", "Esther", "Adelheid",
              "Brigitt", "Lisbeth", "Elsbeth", "Irmgard", "Mechthild", "Walburg", "Notburg", "Kriemhild", "Beatrix",
              "Lilith", "Sibyl", "Maří"}
JMENA_OBOJI = {"Nikola", "Andrea", "Saša", "Sasa", "Luca", "Mika", "Kim", "Jona", "Elia", "Noa"}   # rozhodne příjmení


# „Vrba (křestní jméno nečteno)“, ne „Anna Malá (druhé křestní jméno Marie)“
NEZNAME_KRESTNI = re.compile(r"\((?![^)]*druh[éá])[^)]*(?:křestní[^)]*(?:nečt|nečit|nezn|nezji|chyb|\?)|(?:nečt|nečit|nezn|nezji)\w*\s+křestní)")


def vypada_na_zenu(jmeno):
    """Podle prvního křestního jména (a příjmení na -ová): True žena, False muž, None nejde poznat (zkratka, „N. N.“,
    „neuveden“, „Vrba (křestní jméno nečteno)“, jméno mužské i ženské bez příjmení na -ová, mužské jméno s příjmením na -ová)."""
    slova = re.sub(r"\(.*?\)", "", jmeno or "").split()
    if not slova or "neuveden" in jmeno or NEZNAME_KRESTNI.search(jmeno) or not slova[0].isalpha() or len(slova[0]) < 2:
        return None
    krestni = slova[0]
    zensky_tvar = len(slova) > 1 and slova[-1].endswith("ová")   # Nováková × Novák
    if krestni in JMENA_OBOJI:
        return True if zensky_tvar else None
    if krestni in JMENA_MUZ:
        tip = False
    elif krestni in JMENA_ZENA:
        tip = True
    else:
        tip = krestni[-1] in "aeáé"   # Anna, Marie, Kateřina × Jan, Jiří, Matěj
    return None if zensky_tvar and not tip else tip   # mužské jméno s příjmením na -ová: nelze rozhodnout


# Začátky křestních jmen žen v matrikách (česky, německy, latinsky, bez diakritiky); jiná jména = první 3 písmena.
KMENY_ZEN = [("kat", "kath", "cath", "kac"), ("mar", "maj", "mag", "mand", "may"), ("alz", "elz", "elis", "eliz", "els", "bet", "lis"),
             ("lud", "lid", "lyd"), ("zof", "sof", "soph"), ("joh", "joan", "jan"), ("roz", "ros", "ruz"), ("zuz", "sus", "zus"),
             ("urs", "vor", "wor", "ors"), ("ter", "ther"), ("bar", "var"), ("eva", "evy", "evu", "evo", "eve", "ewa", "eff"),
             ("fran", "ffr"), ("jud", "jit"), ("anez", "agn", "anies", "agni"), ("ver", "wer"), ("vik", "wik", "vic"), ("apo", "app", "abel"),
             ("ann",), ("ant",)]


def bez_hacku(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if not unicodedata.combining(c))


def jina_matka_ve_krtu(P, zaz, prep):
    """Osoby, jejichž vlastní křest nejmenuje matku ze stromu: [(číslo, klíč zápisu, matka)]. Bývá to jmenovec."""
    texty = {z.get("klic"): bez_hacku(f"{z.get('shrnuti') or ''} {(prep.get(z.get('klic')) or {}).get('orig') or ''} "
                                      f"{(prep.get(z.get('klic')) or {}).get('cs') or ''}") for z in zaz}
    nalezy = []
    for k, p in sorted((k, p) for k, p in P.items() if isinstance(k, int)):
        matka, otec = P.get(2 * k + 1, {}), P.get(2 * k, {})
        jmena = [bez_hacku(j) for j in re.findall(r"[^\W\d_]{3,}", re.sub(r"\S+ová\b", "", matka.get("n", "")))]
        vlastni, tata = bez_hacku(p.get("n", "")).split(" ")[0][:5], bez_hacku(otec.get("n", ""))[:3]
        if not jmena or "neuveden" in matka["n"] or len(vlastni) < 3 or "matka-ve-krtu" in (p.get("overeno") or {}):
            continue
        kmeny = {x for j in jmena for x in next((s for s in KMENY_ZEN if j.startswith(s)), (j[:3],))}
        for r in p.get("r", []):
            m = re.search(r"_krest_([a-z]+)", r)
            t = texty.get(r)
            deti = [r2 for x in (k // 2, k ^ 1) for r2 in P.get(x, {}).get("r", [])]   # křest jejího dítěte stejného jména
            if (t and m and m[1].startswith(vlastni) and r not in deti and (not tata or tata in t)
                    and not re.search(r"\b(?:" + "|".join(kmeny) + ")", t)):
                nalezy.append((k, r, matka["n"]))
    return nalezy


def druhy_pad(jmeno):
    """Možné tvary 2. pádu křestního jména: Jan → Jana, Matěj → Matěje, Marek → Marka, Jiří → Jiřího, Anna → Anny."""
    if jmeno[-1] in "íý":
        return {jmeno + "ho"}
    if jmeno[-1] == "a":
        return {jmeno[:-1] + ("i" if jmeno[-2:-1] in "cčjšž" else "y"), jmeno[:-1] + "e"}
    if jmeno[-1] in "eě":
        return {jmeno}
    kratsi = {jmeno[:-2] + jmeno[-1] + "a"} if re.search(r"[^aeiouy]e[klc]$", jmeno) else set()
    return kratsi or {jmeno + ("e" if jmeno[-1] in "cčjřšžsxz" else "a"), jmeno + "a"}


# sourozenec = má s předkem k společné rodiče, dite = jiné dítě předka k, polo = společný je jen jeden rodič
SIDE_POLE = {"vztah": ("sourozenec", "dite", "manzel", "pribuzny"), "polo": (True, "otec", "matka"), "sex": ("M", "F"), "st": ("doc", "prob", "fam", "mh")}


OKOLI = "## Co se dělo kolem naší rodiny"   # přesně tento nadpis hledá web (web/src/lib/zajimavosti.js)


def nadpis_okoli(text):
    """Nadpisy v zajimavosti.md, které mají být oddílem o okolí rodiny, ale web je tak nepozná."""
    holy = lambda t: re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", t.casefold()))
    nadpisy = [l.rstrip() for l in re.sub(r"<!--.*?-->", "", text, flags=re.S).splitlines() if l.startswith("#")]
    podobne = [l for l in nadpisy if l != OKOLI and difflib.SequenceMatcher(None, holy(l), holy(OKOLI)).ratio() > 0.85]
    return [f"nadpis „{l}“ web nepozná, napiš přesně „{OKOLI}“" for l in podobne] + (
        [f"oddíl „{OKOLI}“ je tu {nadpisy.count(OKOLI)}krát, má být jeden"] if nadpisy.count(OKOLI) > 1 else [])


def nezalozeni_rodice(P, SIDE, SAME, zaz, neznamy):
    """Předci, jejichž údaje nebo vlastní zápis jmenují rodiče, který ve stromu chybí: [(číslo, "otec"/"matka", jméno, kde)]."""
    muzi, zeny, jmena_zen = set(), set(), set()
    for p in [*P.values(), *SIDE]:
        jm = re.match(r"[^\W\d_]{3,}", p.get("n") or "")
        zena = jm and vypada_na_zenu(p["n"])
        if zena is not None and jm and jm[0][0].isupper():
            (zeny if zena else muzi).update(druhy_pad(jm[0]))
            if zena:
                jmena_zen.add(jm[0])
    muzi -= zeny
    texty = {z.get("klic"): z.get("shrnuti") or "" for z in zaz}
    # „syn sedláka Jana Nováka a jeho ženy Anny“: mezi „syn“ a jménem jen malá písmena a †, u jména dítěte je 1. pád
    vazby = [re.compile(rf"\b(?:{kdo})\s+" r"((?:(?:†|po|[a-záčďéěíňóřšťúůýž]+)\s+){0,4})([^\W\d_]+)([^.;]*)")
             for kdo in ("syn|syna|synem", "dcera|dcery|dceru|dcerou")]
    nalezy = []
    for k, p in sorted((k, p) for k, p in P.items() if isinstance(k, int) and k not in SAME and not neznamy(p)):
        if "nezalozeni-rodice" in (p.get("overeno") or {}):
            continue
        mista = [k] + [a for a, c in SAME.items() if c == k and isinstance(a, int)]
        chybi = [kdo for kdo, o in (("otec", 0), ("matka", 1))
                 if not any((r := P.get(SAME.get(2 * m + o, 2 * m + o))) and not neznamy(r) for m in mista)]
        krestni = bez_hacku(p.get("n", "")).split(" ")[0][:5]
        if not chybi or len(krestni) < 3:
            continue
        vazba = vazby[k % 2]   # lichá čísla jsou ženy: „dcera“ v zápisu muže je nevěsta nebo jeho dítě
        useky = [("údaj", m) for f in p.get("f", []) if isinstance(f, str) and (m := re.match(r"(?:nemanželsk[ýá]\s+)?" + vazba.pattern, f))
                 and m[2] not in jmena_zen]   # „dcera Marie“ může být dítě: 1. a 2. pád jsou stejné
        deti = {r for m in mista for r in P.get(m // 2, {}).get("r", [])}   # zápis jejího dítěte stejného jména
        partner = {r for m in mista for r in P.get(m ^ 1, {}).get("r", [])}   # křest a úmrtí společného dítěte citují oba
        sam = druhy_pad(p["n"].split()[0])
        prijmeni = bez_hacku((re.sub(r"\(.*?\)", "", p["n"]).split()[1:] or [""])[-1])
        for r in p.get("r", []):
            druh = re.search(r"_(krest|snatek|umrti)_(.+)", r)
            casti = druh[2].split("_") if druh else []
            if (not druh or r in deti or druh[1] != "snatek" and r in partner
                    or not any(c.startswith(krestni) and prijmeni[:2] in ("", d[:2]) for c, d in zip(casti, casti[1:]))):
                continue
            for m in vazba.finditer(texty.get(r, "")):   # jméno osoby těsně před „syn/dcera“
                pred = re.split(r"[.;]|\b(?:syn|dcer)", texty[r][max(0, m.start() - 90):m.start()])[-1]
                if druh[1] == "umrti" and m[2] in sam:   # „Jiří, syn Jiřího, 24 let“ bývá její dítě
                    break
                if any(bez_hacku(w).startswith(krestni[:4]) for w in re.findall(r"[^\W\d_]+", pred)[-6:]):
                    useky.append((r, m))
                    break
        for kde, m in useky:
            if (m[3].split() or [""])[0] in jmena_zen:   # „od křtu syna Pavla Dorota“: jméno dítěte a jeho matky
                continue
            otec = m[2] if m[2] in muzi else None
            matka = m[2] if m[2] in zeny else next((w for w in re.findall(
                r"\ba\s+(?:†\s*)?(?:(?:jeho|manželky|ženy|matky|zemřelé)\s+){0,3}(?:†\s*)?([^\W\d_]+)", m[3])[:1] if otec and w in zeny), None)
            for kdo, jm in (("otec", otec), ("matka", matka)):
                if jm and kdo in chybi:
                    chybi.remove(kdo)
                    nalezy.append((k, kdo, jm, kde, m[0][:90]))
    return nalezy


def zaznamy_mimo_tabulku(path):
    """Počet nadpisů s datem v deníku vedeném po nadpisech; precteno.py, web ani počet řádků je nevidí."""
    if not os.path.exists(path):
        return 0
    with open(path, encoding="utf-8-sig") as f:
        return sum(bool(re.match(r"#{2,6}\s.*\b(?:\d{4}-\d{2}-\d{2}|\d{1,2}\.\s*\d{1,2}\.\s*\d{4})", l)) for l in f)


def dvojita_cisla(zdroj):
    """Čísla osob zapsaná v `P = {…}` víckrát (druhý zápis tiše přepíše první); čte se strom Pythonu, ne text."""
    try:
        strom = ast.parse(zdroj)
    except SyntaxError:
        return []
    for uzel in strom.body:
        if isinstance(uzel, ast.Assign) and isinstance(uzel.value, ast.Dict) \
                and any(isinstance(t, ast.Name) and t.id == "P" for t in uzel.targets):
            klice = [k.value for k in uzel.value.keys if isinstance(k, ast.Constant) and isinstance(k.value, int)]
            return sorted({k for k in klice if klice.count(k) > 1})
    return []


# Závorka, která u čp. označuje jiný zdroj než zápis (strom, vyprávění, pozemková kniha, kronika, literatura, PK) nebo
# cituje matriku „(N 1780 sn. 5)“; obecná „(kniha …)“ ani „(z Hořic str. 3)“ čp. neomluví.
ZDROJ_CP = re.compile(r"\([^)]*\b(?:strom|vyprávění|rodin)|\((?:podle |dle |z )?(?:pozemkov\w* knih\w*|kronik\w*|literatur\w*|PK\s*\d)", re.I)
CITACE_MATRIKY = re.compile(r"\([NOZ] [\dA-ZÁČĎÉÍŇÓŘŠŤÚŽ][^)]*\b(?:pag|str|sn|fol)\.")


def je_predek(p, d):
    """Je číslo p týmž číslem jako d, nebo jeho předkem (Kekuléovo číslo: rodič má číslo děleno dvěma)?"""
    while d > p:
        d //= 2
    return d == p


# Poznámka, která už říká, že je nejistá vazba (ne „povoláním pravděpodobně kovář“).
NAPOJENI = re.compile(r"(?i)napojení|vede přes|\bprob\b|\bvazb|pravděpodobn\w*\s+(?:předek|předk|rodič|syn|dcer|otec|matk|totož)")


def slabsi_clanek(k, P, SAME):
    """Nejbližší potomek na cestě k osobě 1, který není doložený ani od rodiny, nebo None (vazba je pevná)."""
    while k > 1:
        k //= 2
        p = P.get(SAME.get(k, k))
        if p and p.get("st", "unk") in ("prob", "mh", "unk"):
            return SAME.get(k, k)
    return None


def delka_data(tokeny):
    """Kolik prvních slov faktu patří datu („asi 1720“, „květen 1789“, „před XI 1834“)."""
    i = 0
    while i < len(tokeny) and (DATUM_TOKEN.match(tokeny[i]) or i + 1 < len(tokeny)
                               and re.fullmatch(r"(?:I{1,3}|IV|VI{0,3}|IX|XI{0,2})\.?", tokeny[i])
                               and re.fullmatch(r"\d{4}[,;]?", tokeny[i + 1])
                               and not (i and re.fullmatch(r"\d{4}", tokeny[i - 1]))):
        i += 1
    return i


def research_log_stats(path):
    """Počet řádků deníku s číslem nebo textovým ID (1, BA-1, STR-10) a ID, která se opakují (bez ohledu na velikost písmen)."""
    id_re = re.compile(r"^\|\s*(\d+|[A-Za-z][A-Za-z0-9]*-\d+)\s*\|")
    videno, duplicity, radku = {}, set(), 0
    if not os.path.exists(path):
        return radku, []
    with open(path, encoding="utf-8-sig") as f:
        for l in f:
            m = id_re.match(l)
            if not m:
                continue
            radku += 1
            klic = m.group(1).casefold()
            if klic in videno:
                duplicity.add(videno[klic])
            else:
                videno[klic] = m.group(1)
    return radku, sorted(duplicity, key=str.casefold)


DALEKO_KM = 40


def vzdalene_obce(P, mista, muz, fary):
    """Obce předků (od 8), které jsou daleko od všech ostatních obcí osoby, jejích rodičů, partnera a dítěte."""
    body = {}
    for n, e in mista.items():
        try:
            if "lat" in e and not e.get("hypoteza"):
                body[n] = (re.compile(e.get("re") or re.escape(n)), e["lat"], e["lon"])
        except re.error:   # špatný výraz hlásí kontrola míst
            pass

    def km(a, b):
        (_, y1, x1), (_, y2, x2) = body[a], body[b]
        return math.hypot((y1 - y2) * 111.2, (x1 - x2) * 111.2 * math.cos(math.radians(y1)))

    obce = {}
    for k, p in P.items():
        if isinstance(k, int) and p.get("f"):
            text = vlastni_text(p["f"], muz(k, p))
            obce[k] = {n for n, (rx, *_) in body.items() if zil_v(text, rx, fary) and any(vlastni_zminka(rx, f) for f in p["f"])}
    for k in sorted(x for x in obce if x >= 8):
        rodina = set().union(*(obce.get(x, set()) for x in (k // 2, k ^ 1, 2 * k, 2 * k + 1)))
        for n in sorted(obce[k] - rodina):
            jine = (obce[k] | rodina) - {n}
            d = min((km(n, x) for x in jine), default=0)
            if d > DALEKO_KM:
                f, m = next((f, m) for f in P[k]["f"] for m in [body[n][0].search(f)] if m)
                yield k, n, round(d), f[max(0, m.start() - 30):m.end() + 20]


def main():
    err, warn, info = [], [], []
    vse = "--vse" in sys.argv[1:]

    def vypis(polozky, n, oddelovac="; "):   # výčet v jednom upozornění: prvních n, s --vse všechny
        return oddelovac.join(polozky if vse else polozky[:n]) + ("" if vse or len(polozky) <= n else " …")
    ns = {}
    try:
        exec(open(os.path.join(DATA, "osoby.py"), encoding="utf-8-sig").read(), ns)
    except Exception as e:  # noqa: BLE001
        sys.exit(f"CHYBA: data/osoby.py nejde načíst: {e}")
    P, SIDE, LINES, SAME = ns.get("P", {}), ns.get("SIDE", []), ns.get("LINES", {}), ns.get("SAME", {})
    dvoji = dvojita_cisla(open(os.path.join(DATA, "osoby.py"), encoding="utf-8-sig").read())
    if dvoji:
        err.append(f"osoba je v data/osoby.py dvakrát (druhý zápis tiše přepíše první): {', '.join(map(str, dvoji))}")
    zaz = jload("zaznamy.json", [])
    svazky, prep, hl = jload("svazky.json", {}), jload("prepisy.json", {}), jload("zvyrazneni.json", {})
    keys = [z.get("klic") for z in zaz]
    dup = {k for k in keys if keys.count(k) > 1}
    if dup:
        err.append(f"zápisy se stejným klíčem: {sorted(dup)}")
    keys = set(keys)

    if 1 not in P:
        err.append("chybí osoba 1 (výchozí osoba rodokmenu)")
    for k, p in P.items():
        if not isinstance(k, int) or k < 1:
            err.append(f"osoba {k!r}: číslo musí být kladné celé číslo")
            continue
        if k > 1 and k // 2 not in P and k not in SAME:
            warn.append(f"osoba {k} ({p.get('n')}): v rodokmenu chybí její dítě {k // 2} – je číslo správně?")
        zena = vypada_na_zenu(p.get("n", "")) if k > 1 else None
        if zena is not None and zena != (k % 2 == 1):
            warn.append(f"osoba {k} ({p.get('n')}): sudé číslo je otec, liché matka, ale jméno vypadá na "
                        f"{'ženu' if zena else 'muže'} – nejsou rodiče prohození?")
        st = p.get("st", "unk")
        if st not in ("doc", "prob", "fam", "mh", "unk"):
            err.append(f"osoba {k}: neznámý stav '{st}'")
        for r in p.get("r", []):
            if r not in keys:
                err.append(f"osoba {k} ({p.get('n')}) cituje neexistující zápis '{r}'")
        if st == "doc" and not p.get("r"):
            warn.append(f"osoba {k} ({p.get('n')}) je 'doc' (doloženo), ale necituje žádný zápis")
    for s in SIDE:
        if s.get("k") not in P:
            err.append(f"boční příbuzný '{s.get('n')}' patří k neexistující osobě {s.get('k')}")
        for pole, povolene in SIDE_POLE.items():
            if pole in s and s[pole] not in povolene:
                err.append(f"boční příbuzný '{s.get('n')}' má neznámou hodnotu {pole}={s[pole]!r} (povolené: {', '.join(map(str, povolene))})")
        if s.get("polo") is True and s.get("vztah") == "sourozenec":
            warn.append(f"boční příbuzný '{s.get('n')}': u nevlastního sourozence napiš společného rodiče, polo=\"otec\" nebo \"matka\"")
        for r in s.get("r", []):
            if r not in keys:
                err.append(f"boční příbuzný '{s.get('n')}' cituje neexistující zápis '{r}'")
        if not (s.get("t") or "").strip():
            warn.append(f"boční příbuzný '{s.get('n')}' nemá text (t) – na webu bude jen jméno")
    for a, c in SAME.items():
        if isinstance(a, int) and isinstance(c, int) and (je_predek(a, c) or je_predek(c, a)):
            err.append(f"SAME: {a} -> {c}, ale jedno číslo je předkem druhého – osoba by byla svým vlastním předkem")
        elif c not in P:
            err.append(f"SAME: {a} -> {c}, ale osoba {c} neexistuje")
        elif not P[c].get("n") or P[c]["n"] in ("?",) or P[c]["n"].startswith(("otec neuveden", "matka neuvedena")):
            err.append(f"SAME: {a} -> {c}, ale osoba {c} je zástupná (bez jména) – alias musí ukazovat na skutečnou osobu")
    for k in LINES:
        if k not in range(8, 16):
            err.append(f"LINES: rod {k} – rody mají čísla 8 až 15 (pradědečci a prababičky)")
    nazvy = {}
    for k, v in sorted(LINES.items()):
        nazvy.setdefault(str(v[0]).strip().lower(), []).append(k)
    for n, ks in nazvy.items():
        if len(ks) > 1:
            err.append(f"LINES: rody {', '.join(map(str, ks))} mají stejný název „{LINES[ks[0]][0]}“ – rozliš je "
                       "(např. „Novákové z Holic“ a „Novákové z Chrudimi“), web by je jinak nerozlišil")
    for d in jload("dokumenty.json", []):
        if isinstance(d, dict) and not (d.get("popis") or "").strip():
            warn.append(f"dokument {d.get('img')} nemá popis – na webu bude bez popisku")
        if isinstance(d, dict) and d.get("img") and not os.path.exists(os.path.join(ROOT, "vyrezy", d["img"] + ".jpg")):
            warn.append(f"dokument {d.get('img')}: chybí vyrezy/{d['img']}.jpg – na webu se nezobrazí "
                        "(originál z dokumenty/ zmenši do vyrezy/, reference/data.md)")
    for i, x in enumerate(ns.get("ISSUES", [])):
        if not (isinstance(x, str) or (isinstance(x, (tuple, list)) and len(x) == 2
                                       and all(isinstance(y, str) for y in x))):
            err.append(f"ISSUES[{i}]: má být text, nebo dvojice (\"Otázka\", \"Stav…\"), ne {type(x).__name__} "
                       f"{str(x)[:60]} – export webu by na tom spadl")
    for i, h in enumerate(ns.get("HYPOTEZY", [])):
        if not isinstance(h, dict):
            err.append(f"HYPOTEZY[{i}]: má být dict(rod=…, nadpis=…, text=…, polozky=[…], zaznamy=[…]), ne "
                       f"{type(h).__name__} {str(h)[:60]} – na webu by se nezobrazila (reference/data.md)")
        elif any(not (isinstance(x, (tuple, list)) and len(x) == 2) for x in h.get("polozky", [])):
            err.append(f"HYPOTEZY[{i}]: každá položka v „polozky“ má být dvojice (\"jméno\", \"text\") – export by spadl")
    for k, t in jload("prepisy.json", {}).items():
        if not isinstance(t, dict):
            err.append(f"prepisy.json „{k}“: má být {{\"orig\": …, \"cs\": …}}")
            continue
        nezname = sorted(set(t) - {"orig", "cs"})
        if nezname:
            warn.append(f"prepisy.json „{k}“: neznámý klíč {', '.join(nezname)} – web čte jen „orig“ (přepis) "
                        "a „cs“ (překlad), text se nezobrazí")
        elif not (t.get("cs") or "").strip():
            warn.append(f"prepisy.json „{k}“: chybí překlad („cs“)")

    cited = ({r for p in P.values() for r in p.get("r", [])} | {r for s in SIDE for r in s.get("r", [])}
             | {r for h in ns.get("HYPOTEZY", []) if isinstance(h, dict) for r in h.get("zaznamy", [])}
             | set(jload("web.json", {}).get("zapisy_bez_osoby_schvaleno") or []))   # záměrně bez osoby (místní událost)
    for z in zaz:
        k = z.get("klic", "?")
        for f in ("klic", "druh", "datum", "nazev", "shrnuti"):
            if not z.get(f):
                err.append(f"zápis {k}: chybí pole '{f}'")
            elif f in ("datum", "nazev", "shrnuti"):
                h = z[f]
                if not isinstance(h, str) or len(h.strip()) < 2:   # skript vzal text místo seznamu a uložil jen první písmeno
                    err.append(f"zápis {k}: pole '{f}' je zkomolené ({h!r}) – oprav podle snímku nebo zálohy")
                elif f == "datum" and not re.search(r"\d{4}", h):
                    warn.append(f"zápis {k}: datum „{h}“ nemá čtyřmístný rok")
        if z.get("svazek") and z["svazek"] not in svazky:
            err.append(f"zápis {k}: svazek '{z['svazek']}' není v data/svazky.json")
        if z.get("ukazka"):   # vymyšlený zápis ukázkové rodiny – nemá snímek ani přepis
            continue
        if not z.get("odkaz") and not svazky.get(z.get("svazek", ""), {}).get("url"):
            warn.append(f"zápis {k}: chybí odkaz na snímek (pole 'odkaz')")
        if not os.path.exists(os.path.join(ROOT, "vyrezy", k + ".jpg")):
            warn.append(f"zápis {k}: chybí výřez vyrezy/{k}.jpg")
        elif k not in hl:
            warn.append(f"zápis {k}: chybí rámeček (tools/ramecek.py)")
        if k not in prep:
            warn.append(f"zápis {k}: chybí přepis a překlad v data/prepisy.json")
        if k not in cited:
            warn.append(f"zápis {k}: necituje ho žádná osoba (doplnit do 'r' u osoby nebo bočního příbuzného; záměr → web.json „zapisy_bez_osoby_schvaleno“)")

    znamy = [k for k in range(8, 16) if P.get(k, {}).get("st") in ("doc", "prob")]
    chybi = [f"{k} ({P[k].get('n', '?')})" for k in znamy if k not in LINES]
    if chybi:   # bez LINES web neukáže rody ani barvy ve vějíři
        warn.append(f"LINES: chybí rod pro {', '.join(chybi)}"
                    " – jakmile znáš pradědečky a prababičky (8–15), vyplň v data/osoby.py LINES (reference/data.md)")

    # Časová návaznost: stejná pravidla ukazuje web na stránce Časová osa; ověřený údaj se odškrtne polem overeno.
    for k in sorted(k for k in P if isinstance(k, int) and chronologie):
        o = P[k].get("overeno")
        if o is None:
            continue
        if not isinstance(o, dict):
            warn.append(f"osoba {k}: overeno má být slovník {{\"pravidlo\": \"proč údaj platí\"}}")
            continue
        for x in o:
            if x not in (*chronologie.PRAVIDLA, "matka-ve-krtu", "nezalozeni-rodice", "cas"):
                warn.append(f"osoba {k}: overeno – neznámé pravidlo '{x}' (platná: {', '.join(chronologie.PRAVIDLA)})")
    if strom_cas:   # totéž, co by web nakreslil v pohledu „V čase“
        warn += [f"{x}; oprav údaj, nebo přidej k osobě overeno={{\"cas\": \"proč platí\"}}" for x in strom_cas.kontrola(P, SIDE, SAME, jload("zaznamy.json", []))]
        err += strom_cas.kontrola_historie(jload("historie.json", {}), jload("mista.json", {}))
    for v in chronologie.kontrola(P, SAME) if chronologie else []:
        warn.append(f"časová návaznost u osoby {v.k}: {v.text} Pokud údaj platí, přidej k osobě {v.k} "
                    f"do overeno: \"{v.pravidlo}\": \"proč údaj platí\"")

    for k, r, matka in jina_matka_ve_krtu(P, zaz, prep):
        warn.append(f"osoba {k} ({P[k].get('n')}): zápis o křtu {r} nejmenuje matku ze stromu ({matka}) – není to křest jmenovce, "
                    f"nebo jiná matka? Když je to v pořádku, přidej k osobě {k} do overeno: \"matka-ve-krtu\": \"proč údaj platí\"")

    mista = jload("mista.json", {})
    vzory = []
    for n, e in mista.items():
        try:
            vzory += [re.compile(e.get("re") or re.escape(n))] if "lat" in e else []
        except re.error:   # špatný výraz hlásí kontrola míst níž
            pass
    muz = lambda k, p: p.get("sex", "M") == "M" if k == 1 else k % 2 == 0   # noqa: E731
    fary = jload("web.json", {}).get("mapa_fary") is True   # stejná volba jako v export_web.py
    schvaleno = jload("web.json", {}).get("mapa_bez_obce_schvaleno") or []   # obec v zápisu nejistá
    if not isinstance(schvaleno, list):
        err.append("web.json: mapa_bez_obce_schvaleno má být seznam čísel osob, např. [370, 586]")
        schvaleno = []
    bez_obce_ok = set()
    for x in schvaleno:
        if isinstance(x, int) and not isinstance(x, bool) or isinstance(x, str) and x.isdigit():
            bez_obce_ok.add(int(x))
        else:
            err.append(f"web.json: mapa_bez_obce_schvaleno obsahuje „{x}“ – má to být číslo osoby")
    bez_mista = [k for k, p in sorted(P.items()) if isinstance(k, int) and p.get("st") == "doc" and p.get("f")
                 and k not in bez_obce_ok and not any(zil_v(vlastni_text(p["f"], muz(k, p)), rx, fary) for rx in vzory)]
    if bez_mista:   # mapa na webu ukáže jen obce z data/mista.json, kde osoba sama žila (ne obec matky, fara…)
        seznam = ", ".join(f"{k} {P[k].get('n', '?')}" + (f" [{', '.join(s)}]" if (s := slova_obce(P[k]["f"])) else "")
                           for k in bez_mista)   # všechny – ukázka tří schovala obce, které chyběly
        warn.append(f"mapa: {len(bez_mista)} doložených předků nemá v údajích žádnou svou obec z data/mista.json ({seznam})"
                    " – přidej jejich obce: tools/mista.py pridej \"Obec\", pak tools/mista.py; když obec v zápisu"
                    " nejde určit, přidej číslo osoby do web.json → mapa_bez_obce_schvaleno")
    daleko_ok = jload("web.json", {}).get("mapa_daleko_schvaleno") or []
    if not isinstance(daleko_ok, list):
        err.append("web.json: mapa_daleko_schvaleno má být seznam „číslo obec“, např. [\"72 Olomouc\"]")
        daleko_ok = []
    for k, obec, km, kde in vzdalene_obce(P, mista, muz, fary):
        if f"{k} {obec}" not in daleko_ok:
            warn.append(f"mapa: osoba {k} {P[k].get('n', '?')} je u obce {obec}, {km} km od ostatních obcí své i nejbližší"
                        f" rodiny („…{kde}…“) – není to jiné místo stejného jména, kniha nebo příjmení? Oprav údaj nebo `re`"
                        f" v mista.json; když tam opravdu žila, přidej \"{k} {obec}\" do web.json → mapa_daleko_schvaleno")

    def kmeny(s):   # první 4 písmena slov bez diakritiky; text v závorce se nepočítá
        s = "".join(c for c in unicodedata.normalize("NFD", re.sub(r"\(.*?\)", "", s).lower())
                    if not unicodedata.combining(c))
        return {w[:4] for w in re.findall(r"[a-z]{3,}", s)}

    obce = []   # všechny platné výrazy obcí, i bez souřadnic (vzory výš jsou jen obce na mapě)
    for n, e in mista.items():
        try:
            obce.append(re.compile(e.get("re") or re.escape(n)))
        except re.error:
            pass

    def bez_obce(f):   # „× 1950 Holice Karel Hrubý“ → bez obce hned za datem (Holice ≠ Holický), jméno zůstane
        i = re.match(r"×[\s\d.,?/–-]*", f).end()
        for rx in obce:
            m = rx.match(f, i)
            if m and m.end() > i:
                return f[:i] + " " + f[re.compile(r"\w*").match(f, m.end()).end():]
        return f

    def neznamy(p):   # jako placeholder() v export_web.py
        return p.get("n", "").startswith(("otec neuveden", "matka neuvedena")) or p.get("n", "") in ("", "?")

    for k, kdo, jm, kde, text in nezalozeni_rodice(P, SIDE, SAME, zaz, neznamy):
        warn.append(f"osoba {k} ({P[k].get('n')}): {kdo} chybí ve stromu, ale data tuto osobu jmenují ({kde}: „{text}“) – založ ji, "
                    f"nebo přidej k osobě {k} do overeno: \"nezalozeni-rodice\": \"proč ji nezakládat\"")

    # vazba na původní strom (ged/uid z ged_import.py) – pro sloučení s MyHeritage (ged_export.py --rozdil)
    gedy = {}
    for k, p in P.items():
        g = p.get("ged")
        if g is None:
            continue
        if not isinstance(g, str) or not re.fullmatch(r"@[^@\s]+@", g):
            err.append(f"osoba {k}: ged {g!r} není ID osoby z GEDCOM (tvar @I123@)")
            continue
        gedy.setdefault(g, []).append(k)
    for g, ks in gedy.items():
        hlavni = {SAME.get(k, k) for k in ks}
        if len(hlavni) > 1:
            warn.append(f"osoby {', '.join(map(str, sorted(ks)))} mají stejné ged {g} – jde o tutéž osobu (pak SAME), "
                        "nebo je jedno ID špatně")
    if gedy:
        bez = sorted(k for k, p in P.items() if isinstance(k, int) and k not in SAME and not neznamy(p) and not p.get("ged"))
        if bez:
            info.append(f"{len(bez)} osob bez vazby na původní strom (ged) – nově zjištěné, při sloučení s MyHeritage "
                        f"budou nové osoby: {', '.join(map(str, bez[:20]))}{' …' if len(bez) > 20 else ''}")
    slabe = {}   # předek je doložený jen tak dobře jako nejslabší článek řetězu k osobě 1 (reference/matriky.md)
    for k, p in P.items():
        if isinstance(k, int) and k > 1 and k not in SAME and p.get("st") in ("doc", "fam") \
                and not NAPOJENI.search(p.get("note") or ""):
            for misto in [k] + sorted(a for a, c in SAME.items() if c == k and isinstance(a, int)):   # i druhé místo ve stromu
                d = slabsi_clanek(misto, P, SAME)
                if d:
                    slabe.setdefault(d, []).append(f"{k}" if misto == k else f"{k} (jako {misto})")
    if slabe:
        info.append(f"{len({x.split()[0] for ks in slabe.values() for x in ks})} předků je doc nebo fam, ale k osobě 1 vedou přes slabší článek, takže "
                    "jejich napojení je jen pravděpodobné – napiš to do note („napojení pravděpodobné, vede přes …“): "
                    + vypis([f"přes {d} ({P[d].get('n')}, {P[d].get('st', 'unk')}): "
                             + vypis(sorted(ks, key=lambda x: int(x.split()[0])), 10, ", ") for d, ks in sorted(slabe.items())], 5))
    bez_carky, mimo_mista = [], []
    krestni_jmena = {((p.get("n") or "").split() or [""])[0] for p in [*P.values(), *SIDE]}
    for k, p in P.items():   # sňatek „× Jméno“ má jmenovat partnera na sousedním čísle (k ^ 1, SAME vzít v úvahu)
        satky = [kmeny(bez_obce(f)) for f in p.get("f", []) if isinstance(f, str) and f.startswith("×")]
        satky = [s for s in satky if s]
        if not isinstance(k, int) or not satky:
            continue
        kandidati = {k ^ 1} | {a ^ 1 for a, c in SAME.items() if c == k and isinstance(a, int)}
        partneri = {sp for sp in {SAME.get(sp, sp) for sp in kandidati} if sp in P and not neznamy(P[sp])}
        nesezdani = [kmeny(f) for f in p.get("f", []) if isinstance(f, str) and "nesezdán" in f]
        if partneri and not any(kmeny(P[sp].get("n", "")) & s for sp in partneri for s in satky + nesezdani):
            sp = min(partneri)
            warn.append(f"osoba {k} ({p.get('n')}): žádný sňatek (×) nejmenuje partnera {sp} ({P[sp].get('n')})"
                        " – patří sňatek k této osobě, je číslo správně?")
        jmena = set().union(*(kmeny(P[sp].get("n", "")) for sp in partneri)) if partneri else set()
        for f in p.get("f", []):   # „× 1919 Ústí nad Orlicí Josefa Pokorná“ → čárka mezi místem a partnerem
            if not (isinstance(f, str) and f.startswith("×")):
                continue
            tokeny = f[1:].split()   # „× květen 1789 Mikuláš Balvín“ – bez data, ať se měsíc nebere jako místo
            n_data = delka_data(tokeny)
            zbytek = re.sub(r"^[\s\d.,?/–-]*", "", " ".join(tokeny[n_data:]))
            usek = re.sub(r"\(.*?\)", "", zbytek).split(",")[0].split(";")[0]
            usek = re.sub(r"(?<!\w)(?:čp\.|č\.\s?p\.|č\.)\s*\d+[\w/]*", " ", usek)
            slova = usek.split()
            i = next((j for j, w in enumerate(slova) if kmeny(w) & jmena), None)
            if i:
                bez_carky.append(f"{k}: „{f}“ → „… {' '.join(slova[:i])}, {' '.join(slova[i:])}“")
            misto = " ".join(slova[:i] if i is not None else slova)
            # „× asi 1849, Marie Malá (1. manželka)“ – čárka hned za datem a za ní jméno, ne „Řetová, Anna Malá“ ani „Nová Ves“
            bez_mista = (n_data and tokeny[n_data - 1].endswith(",") and len(slova) > 1 and slova[1][:1].isupper()
                         and (slova[0][-1] not in "áéíý" or slova[0] in JMENA_MUZ)
                         and not any(kmeny(x) & jmena for x in re.split(r"[,;]", re.sub(r"\(.*?\)", "", zbytek))[1:]))
            # místo sňatku, které export nenajde v mista.json: obec doplnit, nebo je v „místě“ jméno („Řetová Dorota, …“)
            if misto and not bez_mista and misto not in krestni_jmena and misto[:1].isupper() and not any(rx.search(misto) for rx in obce):
                mimo_mista.append(f"{k}: „{f}“ (místo „{misto}“)")
    if bez_carky:
        warn.append(f"{len(bez_carky)} sňatků bez čárky mezi místem a partnerem (do exportu GEDCOM by se jméno mohlo "
                    "dostat do místa) – oprav v data/osoby.py na „× datum místo, partner“: " + vypis(bez_carky, 5))
    if mimo_mista:
        warn.append(f"{len(mimo_mista)} sňatků s místem, které není v mista.json – export GEDCOM ho nepozná "
                    "(bez čárky místo vynechá, s čárkou vezme text, jak je). Je-li to obec, přidej ji "
                    "(mista.py pridej); je-li v místě jméno nebo jiný text, přepiš fakt na „× datum obec, partner“ "
                    "(nejasné se zeptej uživatele): " + vypis(mimo_mista, 8))
    doplnky = []   # „† 1944 Holice tuberkulóza“ → „† 1944 Holice, tuberkulóza“ (doplněk za místem vždy za čárkou)
    for k, p in P.items():
        for f in p.get("f", []):
            if not (isinstance(f, str) and f[:1] in "*†"):
                continue
            tokeny = f[1:].split()
            i = delka_data(tokeny)
            if i and tokeny[i - 1].endswith(","):
                continue                                   # „* 1890, nemanželský“ – bez místa
            usek = re.split(r",|;|\s[–—]\s(?=[a-záčďéěíňóřšťúůýž])", re.sub(r"\(.*?\)", " ", " ".join(tokeny[i:])))[0]
            usek = re.sub(r"(?<!\w)(?:čp\.|č\.\s?p\.|č\.)\s*\d+[\w/]*", " ", usek)
            slova = usek.split()
            if len(slova) < 2:
                continue
            # doplněk = první slovo s malým písmenem za názvem obce, které není předložka („Holice tuberkulóza“,
            # ne „Ústí nad Orlicí“ ani „v Holicích“); víceslovné obce mají další slova velkým písmenem
            c = next((j for j, w in enumerate(slova) if w[:1].isupper()), None)
            j = next((j for j, w in enumerate(slova) if c is not None and j > c and w[:1].islower()
                      and (w not in PREDLOZKY or j + 1 == len(slova) or slova[j + 1][:1].islower())), None)
            if j is None:
                continue
            misto, zbytek = " ".join(slova[:j]), slova[j:]
            if zbytek and not all(w.isdigit() for w in zbytek):
                doplnky.append(f"{k}: „{f}“ → „… {misto}, {' '.join(zbytek)}“")
    if doplnky:
        warn.append(f"{len(doplnky)} faktů (*, †) s doplňkem za místem bez čárky (v exportu GEDCOM by u obce mimo "
                    "mista.json skončil v místě) – oprav v data/osoby.py na „* datum místo, doplněk“: " + vypis(doplnky, 5))

    # Číslo domu v zápisu: za „čp.“, „č.“, „čís.“, „No“, „N.“, „N°“, „Nro“, „Nr.“, „Haus“, „domu“, v poli „[Dům] …“
    # nebo hned za obcí z mista.json („z Břilic 23“). Datum („5. 1. 1767“, „23. února“, „9. 9bris“), věk, rok
    # ani číslo zápisu, strany či snímku („zápis č. 23“) dům nedokládají.
    mesic = (r"ledna|února|března|dubna|května|června|července|srpna|září|října|listopadu|prosince|"
             r"jänner|januar|feber|februar|märz|april|mai|juni|juli|august|september|oktober|october|november|"
             r"dezember|december|januarii|februarii|martii|aprilis|maii|junii|julii|augusti|septembris|octobris|"
             r"novembris|decembris|[7-9x]bris|10bris|jan|feb|mär|apr|aug|sept?|okt|oct|nov|dez|dec")
    ne_datum = rf"(?!\d|\.\s*(?:\d|(?:{mesic})(?![^\W\d_])))"
    za_cislo = r"(\d+)" + ne_datum
    s_predponou = re.compile(r"(?<![^\W\d_])(?:čp|čís|č|nro|nr|no|n°|n|haus|dům|domu|domě)\.?\s*" + za_cislo, re.I)
    pole_domu = re.compile(r"\[[^\]\n]*(?:dům|domu|haus)[^\]\n]*\]([^\n|\[]*)", re.I)
    po_obci = re.compile(r"\w*,?\s+(\d{1,3})" + ne_datum, re.I)   # číslo hned za obcí, ne rok
    ne_dum = re.compile(r"(?<![^\W\d_])(?:zápis\w*|záznam\w*|stran\w*|str|list\w*|fol|folio|sním\w*|sn|pag)\.?\s*$",
                        re.I)

    def cisla_domu(t):   # každé pole zvlášť, aby se pole „[Dům]“ nepřelilo do dalšího textu
        cisla = {m.group(1) for m in s_predponou.finditer(t) if not ne_dum.search(t[max(0, m.start() - 12):m.start()])}
        cisla |= {c for v in pole_domu.findall(t) for c in re.findall(r"(?<!\d)" + za_cislo, v, re.I)}
        for rx in obce:   # výraz obce se jen hledá, do jiných výrazů se nevkládá (vlastní příznaky a skupiny)
            for m in rx.finditer(t):
                c = po_obci.match(t, m.end())
                if c and m.end() > m.start():
                    cisla.add(c.group(1))
        return cisla
    cisla_zaz = {z.get("klic"): cisla_domu(str(z.get("shrnuti", ""))) | cisla_domu(str(z.get("nazev", ""))) for z in zaz}
    ukazka_zaz = {z.get("klic") for z in zaz if z.get("ukazka")}
    zapisy_osoby = {}   # předek v rodokmenu dvakrát (SAME): zápisy hlavní osoby i všech aliasů
    for k, p in P.items():
        zapisy_osoby.setdefault(SAME.get(k, k), set()).update(p.get("r", []))
    for k, p in P.items():   # čp. z faktů má být v citovaném zápisu
        zapisy = zapisy_osoby.get(SAME.get(k, k), set())
        if p.get("st") != "doc" or not zapisy - ukazka_zaz:   # vymyšlené zápisy ukázky přepis nemají
            continue
        dolozena = set().union(*(cisla_zaz.get(r, set()) | cisla_domu(str(prep.get(r, {}).get("orig", "")))
                                 | cisla_domu(str(prep.get(r, {}).get("cs", ""))) for r in zapisy))
        fakta = [f for f in p.get("f", []) if isinstance(f, str)   # „(podle stromu)“, „(z vyprávění)“ = zdroj označený
                 and not ZDROJ_CP.search(f) and not CITACE_MATRIKY.search(f)
                 and not re.search(r"\([^)]*\bknize\b|\([^)]*,\s*s\.\s*\d", f)   # „v pamětní knize“, „Autor, Dílo, s. 85“
                 and not re.search(r"\([^)]*\b(?:kniha [A-ZÁČĎÉÍŇÓŘŠŤÚŽ]|rodinn\w+ doklad)", f)]   # „(kniha J. Nováka)“
        for c in sorted(set(re.findall(r"čp\.\s*(\d+)", " ".join(fakta))) - dolozena, key=int):
            warn.append(f"osoba {k} ({p.get('n')}): čp. {c} není v žádném citovaném zápisu – ověřit, "
                        "nebo označit zdroj (strom, vyprávění)")

    for name, e in mista.items():
        if "lat" not in e:
            warn.append(f"místo {name}: nemá souřadnice (spusťte tools/mista.py)")
        try:
            re.compile(e.get("re") or "")
        except re.error as ex:
            err.append(f"místo {name}: špatný výraz '{e.get('re')}': {ex}")

    cfg = jload("web.json", {})
    # Chybějící přihlašovací otázku nehlásit pořád – ohlídá ji až nasazení (export_web.py --nasazeni).
    ukazka = ("Rodokmen Novákových", "(ukázka", "vymyšlená rodina", "kovárnu v Holicích čp. 112")
    if any(u in json.dumps(cfg, ensure_ascii=False) for u in ukazka) and "Novák" not in P.get(1, {}).get("n", ""):
        warn.append("web.json: jsou v něm ještě ukázkové texty (Novákovi) – nastav název, příběh a kontakt")

    # Citlivé věci, které jdou na web: ISSUES („Co hledáme“), poznámky a fakta osob, boční příbuzní, texty.
    citlive = re.compile(r"sebevra|vzal[a]? si život|oběsil|zastřelil[a]? se|utopil[a]? se|alkohol|vězen|kriminál|"
                         r"rozvod|rozvedl|psychiatr|léčebn|duševn|rakovin|nemanželsk|cizoložst|dluh|exekuc|interrupc|potrat|"
                         r"příčina:", re.I)   # „† 1990 Praha, příčina: …“ – zdravotní údaj

    hranice = datetime.date.today().year - 100   # posledních ~100 let; staré matriční údaje (nemanželské dítě v 18. stol.) nevadí

    def recent(text):   # datum v závorce („Dovětek (3. 11. 2026)“) je datum zápisu poznámky, ne události
        text = re.sub(r"\(\s*\d{1,2}\.\s*\d{1,2}\.\s*\d{4}\s*\)", "", text)
        return any(int(y) >= hranice for y in re.findall(r"\b(19\d\d|20\d\d)\b", text))

    def popreno(text, m):   # „nejsou dluhy“, „bez dluhů“, „nebyl rozveden“ – slovo je popřené
        return re.search(r"(?:^|\s)(?:bez|žádn\w*|nejsou|nebyl\w*|neměl\w*|nemá\w*|není)\s+(?:\w+\s+)?$",
                         text[max(0, m.start() - 30):m.start()], re.I)
    schvaleno = [s for s in (cfg.get("citlive_schvaleno") if isinstance(cfg.get("citlive_schvaleno"), list) else [])
                 if isinstance(s, str) and len(s.strip()) >= 3]

    def schvalene(text, m):   # uživatel to na web pustil: v web.json „citlive_schvaleno“ je úryvek textu s tímto slovem
        for s in schvaleno:
            i = text.find(s)
            while i >= 0:
                if i <= m.start() and m.end() <= i + len(s):
                    return True
                i = text.find(s, i + 1)
        return False
    texty = [("ISSUES", i if isinstance(i, str) else " ".join(map(str, i.values() if isinstance(i, dict) else i)))
             for i in ns.get("ISSUES", []) if isinstance(i, (str, tuple, list, dict))]
    for k, p in P.items():
        text = " ".join(p.get("f", [])) + " " + p.get("note", "")
        roky = [int(y) for y in re.findall(r"\b1[5-9]\d\d|20\d\d\b", p.get("y", "") + " " + text)]
        texty.append((f"osoba {k}", text + (f" {hranice}" if roky and min(roky) >= 1870 or k < 8 else "")))
    texty += [(f"boční příbuzný {s.get('n')}", s.get("n", "") + " " + s.get("t", "")) for s in SIDE]
    if os.path.exists(os.path.join(DATA, "zajimavosti.md")):
        warn += [f"zajimavosti.md: {x}" for x in nadpis_okoli(open(os.path.join(DATA, "zajimavosti.md"), encoding="utf-8-sig").read())]
    for f in ("zajimavosti.md", "pribeh.md", "pribehy_osob.md"):
        if os.path.exists(os.path.join(DATA, f)):
            obsah = open(os.path.join(DATA, f), encoding="utf-8-sig").read()
            texty += [(f, odst) for odst in re.split(r"\n\s*\n|\n(?=#)", obsah)]   # odstavce i oddíly „## …“
    # na web jdou i hypotézy (stránky rodů) a deník
    for h in ns.get("HYPOTEZY", []):   # web ukazuje nadpis, text i položky „jméno – text“ (chybnou položku hlásí kontrola výš)
        if isinstance(h, dict):
            polozky = " ".join(f"{x[0]} {x[1]}" for x in h.get("polozky", [])
                               if isinstance(x, (tuple, list)) and len(x) == 2 and all(isinstance(y, str) for y in x))
            texty.append((f"hypotéza {h.get('nadpis', '')}", f"{h.get('nadpis', '')} {h.get('text', '')} {polozky}"))
    log = os.path.join(DATA, "research_log.md")
    if os.path.exists(log):   # na web jde celý soubor; v řádku tabulky bez sloupců č. a datum (datum hledání není rok události)
        for n, l in enumerate(open(log, encoding="utf-8-sig"), 1):
            m = re.match(r"^\|\s*(\d+)\s*\|[^|]*\|(.*)$", l)
            texty.append((f"deník ř. {m.group(1)}" if m else f"deník (řádek {n} souboru)", m.group(2) if m else l))
    for i in ns.get("ISSUES", []):   # „Co hledáme“ bere štítek stavu z textu před dvojtečkou
        if isinstance(i, str):
            nazev, t = i, i
        elif isinstance(i, (tuple, list)) and len(i) == 2 and all(isinstance(y, str) for y in i):
            nazev, t = i
        else:
            continue   # chybný záznam už hlásí kontrola výš
        if t and not re.match(r"(Otevřené|Částečně vyřešeno|Vyřešeno|Hypotéza)(\s*\([^)]*\))?:", t):
            warn.append(f"ISSUES: „{nazev[:60]}“ – text nezačíná stavem (Otevřené: / "
                        "Částečně vyřešeno: / Vyřešeno: / Hypotéza:), na webu bude bez štítku")
    for kde, text in texty:
        denik = kde.startswith("deník")   # řádek deníku míchá roky z různých století – rozhoduje jen okolí nálezu
        if not denik and not recent(text):
            continue
        m = next((m for m in citlive.finditer(text) if not schvalene(text, m) and not popreno(text, m)
                  and (not denik or recent(text[max(0, m.start() - 80):m.end() + 80]))), None)
        if m:
            warn.append(f"CITLIVÉ ({kde}): „…{text[max(0, m.start() - 40):m.end() + 40].strip()}…“ – jde na web; "
                        f"zeptej se uživatele, jestli to tam smí být (reference/soukromi.md); když ano, "
                        f"přidej úryvek textu s tím slovem do web.json „citlive_schvaleno“")

    if not os.path.exists(os.path.join(DATA, "pribeh.md")):
        hlavni = min(LINES) if LINES else 8   # bez LINES rod po meči (otec otce otce)
        jmeno = (LINES[hlavni][0] if LINES else
                 (P.get(8) or P.get(1) or {}).get("n", "").split()[-1:] or ["po meči"])
        jmeno = jmeno if isinstance(jmeno, str) else jmeno[0]
        n = max((k.bit_length() for k in P if isinstance(k, int) and k >= 8 and k >> (k.bit_length() - 4) == hlavni),
                default=0)
        if n >= 6:
            warn.append(f"rod {jmeno} má už {n} generací – je čas napsat příběh rodu "
                        f"(data/pribeh.md, reference/pribehy.md); koncept nejdřív ukaž uživateli v chatu")

    pribehy_py = os.path.join(ROOT, "tools", "pribehy.py")
    if os.path.exists(pribehy_py):
        import importlib.util
        spec = importlib.util.spec_from_file_location("pribehy", pribehy_py)
        pribehy = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(pribehy)
        for k, n in pribehy.stale(P, SIDE):
            warn.append(f"příběh osoby {k} ({n}) neodpovídá datům – zkontroluj a uprav data/pribehy_osob.md, "
                        f"pak `python3 -I tools/pribehy.py otisk {k}`")

    log = os.path.join(DATA, "research_log.md")
    rows, duplicity_deniku = research_log_stats(log)
    if not rows and (mimo := zaznamy_mimo_tabulku(log)):
        warn.append(f"deník má {mimo} záznamů pod nadpisy, ale žádný řádek tabulky – tools/precteno.py ani web je neuvidí; "
                    "přepiš je do tabulky | # | datum | zdroj | rozsah | hledáno | výsledek | citace | (reference/data.md)")
    if duplicity_deniku:
        warn.append(f"deník obsahuje opakovaná čísla řádků: {', '.join(duplicity_deniku)} – při slučování deníků "
                    f"zachovej původní ID nebo je přečísluj, ať je v celém deníku jedinečné")
    print(f"{len(P)} osob, {len(zaz)} zápisů, {len(svazky)} svazků, {rows} řádků deníku")
    for e in err:
        print("CHYBA:", e)
    for w in warn:
        print("upozornění:", w)
    for i in info:
        print("informace:", i)
    if not err and not warn:
        print("Vše v pořádku.")
    sys.exit(1 if err else 0)


if __name__ == "__main__":
    main()
