#!/usr/bin/env python3
"""Export dat rodokmenu (data/*) do webu ve složce web/.

Čte data/osoby.py, data/zaznamy.json, data/svazky.json, data/prepisy.json, data/zvyrazneni.json,
data/mista.json, data/web.json, data/dokumenty.json a markdownové poznámky. Zapisuje
web/src/data/site.json, web/src/generated/*, web/public/{img,zdroje}, web/public/prihlaseni.html,
web/nginx.conf, web/apache.htaccess a web/netlify/edge-functions/brana.js.

Spouští se z web/ příkazem `npm run data` (nebo přímo `python3 -I tools/export_web.py`, na Windows `python -I -X utf8 …`).
"""
import datetime, hashlib, html, json, os, re, shutil, subprocess, sys, unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import unquote
if sys.argv[1:2] in (["-h"], ["--help"]):   # nápověda místo pádu
    sys.exit(__doc__.strip())
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8 (cp1250 neumí třeba „→“)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)   # python3 -I složku skriptu nepřidá
import grunty  # noqa: E402
import strom_cas  # noqa: E402
ROOT = os.path.dirname(TOOLS)
DATA = os.path.join(ROOT, "data")
WEB = os.path.join(ROOT, "web")
VYREZY = os.path.join(ROOT, "vyrezy")      # výřezy zápisů a dokumentů (asi 1800 px) – zobrazují se na webu
ZDROJE = os.path.join(ROOT, "zdroje")      # tytéž výřezy v plném rozlišení (proklik)

LINE_COLORS = {8: "#EFB45F", 9: "#F09A78", 10: "#E58AA6", 11: "#B99AE0",
               12: "#86B8E8", 13: "#6FCBB9", 14: "#9CD17A", 15: "#D3D46A"}
STATUS = {"doc": "doloženo matrikou", "prob": "pravděpodobné", "fam": "údaj od rodiny",
          "mh": "jen z cizího rodokmenu", "unk": "neznámé"}
KINDS = {"N": "křest / narození", "O": "sňatek", "Z": "úmrtí", "I": "rejstřík", "S": "sčítání lidu", "J": "jiný pramen"}


def jload(name, default):
    path = os.path.join(DATA, name)
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def load_people():
    ns = {}
    exec(open(os.path.join(DATA, "osoby.py"), encoding="utf-8-sig").read(), ns)
    for name, default in (("P", {}), ("SIDE", []), ("LINES", {}), ("ISSUES", []), ("HYPOTEZY", []), ("SAME", {})):
        ns.setdefault(name, default)
    return ns


def record_rows():
    svazky = jload("svazky.json", {})
    rows = []
    for z in jload("zaznamy.json", []):
        sv = svazky.get(z.get("svazek", ""), {})
        key = z["klic"]
        rows.append(dict(
            key=key, kind=z.get("druh", "J"), date=z.get("datum", ""), title=z.get("nazev", key),
            summary=z.get("shrnuti", ""), scan=z.get("snimek", ""),
            archive=sv.get("archiv", ""), volume=sv.get("svazek", ""), vdesc=sv.get("popis", ""),
            portal=sv.get("portal", "archivu"), url=z.get("odkaz") or sv.get("url", ""),
            img=os.path.exists(os.path.join(VYREZY, key + ".jpg")),
            full=os.path.exists(os.path.join(ZDROJE, key + ".jpg")),
        ))
    return rows


def strip_comments(md):
    """Poznámky <!-- … --> v markdownu jsou pro Clauda, ne pro web."""
    return re.sub(r"<!--.*?-->\n?", "", md, flags=re.S)


def _decline(word, sex, surname):
    """Tvary slova v 1.–5. pádu (nom, gen, dat, akuz, instr); jednoduchá pravidla pro česká jména."""
    w = word
    if sex == "F":
        if surname and w.endswith("á"):
            return [w, w[:-1] + "é", w[:-1] + "é", w[:-1] + "ou", w[:-1] + "ou"]
        if w.endswith("ie"):
            return [w, w, w[:-1] + "i", w[:-1] + "i", w[:-1] + "í"]
        if w.endswith("a"):
            st = w[:-1]
            dat = {"k": st[:-1] + "ce", "h": st[:-1] + "ze", "r": st[:-1] + "ře", "g": st[:-1] + "ze", "ch": st[:-2] + "še"}
            d = next((v for k, v in dat.items() if st.endswith(k)), None) or (st + "ě" if st[-1:] in "dtnbpfvm" else st + "e")
            gen = st + ("i" if st[-1:] in "jščřžcď" else "y")
            return [w, gen, d, st + "u", st + "ou"]
        return [w]
    if surname and w.endswith(("ý", "í")):
        st = w[:-1]
        return [w, st + "ého", st + "ému", st + "ého", st + "ým"] if w.endswith("ý") else [w, w + "ho", w + "mu", w + "ho", w + "m"]
    if w == "Jiří":
        return [w, "Jiřího", "Jiřímu", "Jiřího", "Jiřím"]
    if w.endswith("a"):
        st = w[:-1]
        return [w, st + "y", st + "ovi", st + "u", st + "ou"]
    if w.endswith(("ek", "el", "ec")) and len(w) > 3:
        st = w[:-2] + w[-1]
        if w.endswith("ec"):
            st = w[:-2] + "c"
        return [w, st + ("e" if w.endswith("ec") else "a"), st + "ovi", st + ("e" if w.endswith("ec") else "a"), st + "em"]
    soft = w[-1:] in "jščřžcťňď" or w.endswith("ě")
    end = "e" if soft else "a"
    return [w, w + end, w + "ovi", w + end, w + "em"]


def autolink(md, people, places):
    """Doplní odkazy na osoby a obce (places: [(vzor, adresa, název)]) – první zmínka v každém oddíle, nejednoznačné jméno jen s rokem."""
    forms = {}
    for p in people.values():
        if "Žijící" in (p.get("note") or ""):
            continue
        parts = re.sub(r"\s*\(.*?\)", "", p["name"]).split()
        if len(parts) < 2 or not p.get("sex"):
            continue
        firsts = [_decline(f, p["sex"], False) for f in parts[:-1]]
        last = _decline(parts[-1], p["sex"], True)
        for i in range(5):
            fs = [f[i] if i < len(f) else f[0] for f in firsts]
            ln = last[i] if i < len(last) else last[0]
            forms.setdefault(" ".join(fs + [ln]), set()).add(p["slug"])
    rx_people = re.compile(r"(?<![\w-])(" + "|".join(sorted(map(re.escape, forms), key=len, reverse=True)) + r")(?![\w-])") if forms else None
    rx_places = [(re.compile(r"(?<![\w-])(?:" + pre + r")\w*"), url, name.split()) for pre, url, name in places]

    def year(slug):
        m = re.search(r"-(\d{4})$", slug)
        return m.group(1) if m else None

    out = []
    for sec in re.split(r"(?m)^(?=###? |<h2)", md):
        linked = set(re.findall(r"\]\((/(?:osoba|stranka|misto)/[^)]+?)/?\)", sec))
        linked = {u.rstrip("/") + "/" for u in linked}
        out.append("\n".join(_autolink_line(l, linked, forms, rx_people, rx_places, year) for l in sec.split("\n")))
    return "".join(out)


def _autolink_line(line, linked, forms, rx_people, rx_places, year):
    if line.startswith(("#", "<")):   # nadpis nebo HTML blok: markdownový odkaz by se v něm ukázal jako text
        return line
    protected = [m.span() for m in re.finditer(r"\[[^\]]*\]\([^)]*\)|`[^`]*`|<[^>]+>", line)]
    free = lambda a, b: all(b <= s or a >= e for s, e in protected)
    hits = []
    for m in rx_people.finditer(line) if rx_people else ():
        slugs = forms[m.group(1)]
        if len(slugs) > 1:
            y = re.match(r"\s*\((?:\*\s*)?(\d{4})", line[m.end():])
            slugs = {s for s in slugs if y and year(s) == y.group(1)}
        if len(slugs) == 1 and free(*m.span()):
            hits.append((m.start(), m.end(), f"/osoba/{slugs.pop()}/"))
    for rx, url, words in rx_places:
        for m in rx.finditer(line):
            if jen_nazev(line, m):
                continue
            a = m.start() + (2 if re.match(r"[vzVZ] ", m.group(0)) else 0)
            b = a + len(m.group(0)[a - m.start():].rstrip(" .,;:)–-"))   # vzor typu „Petrovic[^k]“ bere i znak za slovem
            i = next((j for j, w in enumerate(words) if line[a:a + 3].lower() == w[:3].lower()), 0)
            for w in reversed(words[:i]):   # vzor jen na poslední slovo („Plzenec“): přiber „Starém“ před ním
                p = re.search(r"(\w+)\s+$", line[:a])
                if not (p and p.group(1)[:1].isupper() and p.group(1)[:3].lower() == w[:3].lower()):
                    break
                a = p.start(1)
            p = re.search(r"(\w+)\s+$", line[:a])
            if p and re.match(r"(Horn|Doln|Nov|Star|Mal|Velk|Česk|Němec|Hrub)", p.group(1)):
                continue   # „Horní Sloupnice“ je jiná ves než Dolní Sloupnice
            if free(a, b) and not any(a < e and b > s for s, e, _ in hits):
                hits.append((a, b, url))
                break
    keep = []
    for s, e, url in sorted(hits):
        if url not in linked:
            linked.add(url)
            keep.append((s, e, url))
    for s, e, url in reversed(keep):
        line = line[:s] + f"[{line[s:e]}]({url})" + line[e:]
    return line


def person_stories():
    """data/pribehy_osob.md: oddíly „## <Kekulé číslo> Jméno“ → {číslo: (markdown, html)}."""
    path = os.path.join(DATA, "pribehy_osob.md")
    if not os.path.exists(path):
        return {}
    parts = re.split(r"^## +(\d+)\b[^\n]*\n", re.sub(r"<!--.*?-->", "", open(path, encoding="utf-8").read(), flags=re.S), flags=re.M)
    out = {}
    for k, body in zip(parts[1::2], parts[2::2]):
        paras = [p.strip() for p in re.split(r"\n\s*\n", body.strip()) if p.strip()]
        if not paras:
            continue
        out[int(k)] = (body, story_html(body))
    return out


def story_html(body):
    """Markdown příběhu osoby → HTML (odstavce, odkazy, tučné, kurzíva)."""
    def inline(t):
        t = html.escape(t, quote=False)
        t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', t)
        t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
        return re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])", r"<em>\1</em>", t)
    paras = [p.strip() for p in re.split(r"\n\s*\n", body.strip()) if p.strip()]
    return "".join(f"<p>{inline(' '.join(p.split()))}</p>" for p in paras)


def slugify(text):
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def norm_answer(text):
    """Stejná normalizace jako v prihlaseni.html: bez diakritiky, malá písmena, jen a-z0-9."""
    t = unicodedata.normalize("NFD", text)
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]", "", t)


def life(y):
    """Roky narození a úmrtí pro časovou osu („1820–1886“ → (1820, 1886), „* 1955“ → (1955, None))."""
    y = (y or "").strip()
    ys = [int(v) for v in re.findall(r"\d{4}", y)]
    if not ys:
        return None, None
    if y.startswith("*"):
        return ys[0], None
    if y.startswith("†"):
        return None, ys[0]
    return ys[0], ys[1] if len(ys) > 1 else None


def vlastni_zminka(rx, fact):
    """Najde místo ve faktu osoby, ne jen v původu kmotra, svědka nebo porodní báby."""
    for m in rx.finditer(fact):
        usek = fact[:m.start()]
        usek = usek[max(usek.rfind(";"), usek.rfind("(")) + 1:]
        if not re.search(r"kmot|svěd|porodní bá", usek, re.I):
            return True
    return False


def place_event(fact):
    """Událost z údaje osoby: značka (* × † nebo ·), rok a text."""
    yr = re.search(r"\b1[4-9]\d\d\b|\b20[0-2]\d\b", fact)
    return dict(sign=fact[0] if fact[:1] in "*×†" else "·", year=int(yr.group()) if yr else None, text=fact)


def years(y):
    ODHAD = r"^(asi|≈|~|nejspíš|snad|kolem)"   # odhad nesmí vypadat jako doložený rok
    y = (y or "").strip()
    ys = re.findall(r"\d{4}", y)
    if not ys:
        return ""
    if re.match(r"(žil|dolož|zmi|uv[aá]d)", y, re.I):   # „doložen 1724–1728“: roky, kdy žil, ne narození a úmrtí
        return "žil " + (ys[0] if ys[0] == ys[-1] else f"{ys[0]}–{ys[-1]}")
    if re.match(r"\*\s*\?", y):   # „* ? – po 1750“: rok patří úmrtí nebo životu, narození neznáme
        y = y[1:].strip()
    if y.startswith("*"):
        # „* 1826“, „* asi 1700“, „* asi 1652–1657“ (rozmezí narození) → jen narození, odhad se značkou ≈;
        # „* asi 1633 – † 1716“ (za pomlčkou úmrtí) → celý život jako „≈1633–1716“
        body = y[1:].strip()
        h, d, t = body.partition("–")
        if not (d and "†" in t and re.search(r"\d{4}", t)):   # „† ?“ bez roku úmrtí = jen narození
            return "* " + ("≈" if re.match(ODHAD, body) else "") + ys[0] + ("?" if "(?)" in body else "")
        y = (h + "–" + t.replace("†", "")).strip()
    approx = "≈" if re.match(ODHAD, y) else ("před " if re.match(r"před\b", y) else "")
    head, dash, tail = y.partition("–")
    if y.startswith(("?", "†")) or (dash and not re.search(r"\d", head)) or re.match(r"po\b", y):
        # neznámé narození: ukázat jen úmrtí („? – před 1743“ → „† před 1743“, „– po 1921“ → „žil 1921“)
        if re.search(r"\bpo\b", tail or y):
            return "žil " + ys[-1]
        return "† " + ("před " if "před" in y else "") + ys[-1]
    jiste = "?" if "(?)" in head else ""   # „1750 (?) – 1820“ → „1750?–1820“
    if len(ys) == 1:
        return approx + ys[0] + jiste
    # „1889 – před 1936“ → „1889–před 1936“ (ne „1889–?“, horní odhad úmrtí se neztratí), „1849 (?)“ → „1849?“
    second = ("před " if "před" in tail else ("po " if re.search(r"\bpo\b", tail) else "") +
              ("≈" if re.search(r"(asi|≈)", tail) else "")) + ys[-1] + ("?" if "(?)" in tail else "")
    return f"{approx}{ys[0]}{jiste}–{second}"


# Na mapu jen obce, kde osoba sama žila. Údaje zmiňují i cizí obce: faru („fara Prčice“), okres, přívlastek
# („Chlum u Hořic“), rodnou obec matky („roz. Nováková z Bašnic“, „a Juliany z Hovězí“, „a Rosiny, dcery sedláka
# z Hovězí“) a u muže obec nevěsty („× 1758 Hořice Kateřina z Bašnic“). U ženy obec muže zůstává – po svatbě
# obvykle žila u něj. Nejisté jméno „(?)“ vzor nepřeruší („a Marie Josífkové (?) z Humpolce“).
MISTO_CIZI = re.compile(r"(?:\bu|\bfara|\bokres\w*|\bkraj\w*|\bpanství\w*|\boddíl|\bsňatků|\brodu z"
                        r"|\b(?:kaplan|farář|děkan)\w*(?:\s+[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ][\w.]*){0,3}\s+ze?)\s+$")
FARA = re.compile(r"\bfara\s+$")
_Q = r"(?:\s*\(\?\))?"
_JMENO = r"[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ]\w+"
# Rodná obec matky jen ve větě o rodičích („syn Jana a Marie roz. Nováková z Bašnic“, „matka Marie z Bašnic“); vlastní
# původ osoby („roz. Nováková z Bašnic“ u ženy, „rodem z Hořic“, „rozený v Hořicích“) na mapě zůstává.
RODINA = re.compile(rf"\b(?:a|matka)\s+{_JMENO}(?:\s+{_JMENO}){{0,3}}{_Q}(?:\s+roz\.\s+\w+{_Q})?\s+ze?\s+[^,;()]+"
                    rf"|\ba\s+{_JMENO}{_Q},\s+dcery\b[^;]*?\bze?\s+[^,;()]+")


NEVESTA = re.compile(rf"(^×[^,;()]*\(ze?\s+[^()]+\)(?=\s+{_JMENO}))|(?<!ženich )\bze?\s+[^,;()]+")


def vlastni_text(fakty, muz):
    """Údaje osoby bez rodných obcí matky (a u muže bez obce nevěsty ve sňatku) – z toho se hledají obce na mapu."""
    out = []
    for f in fakty:
        f = RODINA.sub("", f)
        if muz:   # jen sňatek až do středníku; „ženich ze …“ je muž sám
            # a „× 1653 Rakovník (ze Šanova) Justýna“ – závorka před jménem nevěsty – je také původ ženicha
            f = re.sub(r"×[^;]*", lambda m: NEVESTA.sub(lambda n: n.group(1) or "", m.group()), f)
        out.append(f)
    return " ".join(out)


def jen_nazev(text, m):
    """Shoda `m` je přídavné jméno v názvu knihy nebo území („v Bílé knize“, „Červené panství“), ne obec."""
    slovo = re.compile(r"\w*").match(text, m.end())
    return bool(re.search(r"(?:[ýáé]|ou|ém|ého|ým)$", text[m.start():slovo.end()])
                and re.compile(r"\s+(?:kni[hz]|matri[kc]|panstv|kraj)").match(text, slovo.end()))


def zil_v(text, rx, fary=False):
    """Obec `rx` je ve vlastním textu osoby jinde než za „fara“, „okres“, „u“ (Chlum u Hořic)…
    S `fary` (web.json: mapa_fary) se počítá i obec za „fara“ – místo křtu nebo sňatku."""
    return any(not jen_nazev(text, m) and (fary and FARA.search(text[:m.start()]) or not MISTO_CIZI.search(text[:m.start()]))
               for m in rx.finditer(text))


# Malá mapka na stránce osoby: místa z jejích údajů podle druhu (* narození / křest, × sňatek, † úmrtí, pohřeb, jinak
# bydliště). Údaj o jiném člověku („otec …“, místo v závorce nebo za další značkou) se nepočítá.
NEJISTE = r"(?:(?:pravděpodobně|nejspíš|zřejmě|snad|možná|asi)\s+)?"
DRUHY = [(t, re.compile(NEJISTE + r"(?:\d\.\s*)?" + vzor, re.I)) for t, vzor in (
    ("birth", r"(?:\*|~(?=\s*\d\d?\.)|narozena?\b|křest\b|pokřtěna?\b)"),
    ("marriage", r"(?:podruhé\s+|potřetí\s+)?(?:×|sňatek\b|svatba\b|oddáni?\b|oddána\b)"),
    ("grave", r"(?:pohřben[aoi]?\b|pohřeb\b)"),
    ("death", r"(?:†|zemřela?\b|padl\b)"))]
JINA_OSOBA = re.compile(NEJISTE + r"(?:otec|matka|děti|bratr|sestra|švagr|sourozenci|kmotři|svědci|svědkové|tentýž|táž|psána?"
                        r"|(?:ve?|při)\s+(?:křtu|sňatku|úmrtí|zápisu)\s+psána?"
                        r"|(?:křest|narození|sňatek|svatba|úmrtí|pohřeb)\s+(?:syn|dcer|vnu|bratr|sest|otc|matk|manžel|dítě|dětí)\w*|zemřela?\s+(?:mu\s+|jí\s+)?(?:otec|matka|manžel|manželka|syn|dcera))\b", re.I)
# „panství X“, „mimo X“, „poddaný X“, „poddaný pánů z X“, „domovská příslušnost do X“ – osoba tam nežila
MISTO_JINDE = re.compile(r"\b(?:mimo|kláštera|panství|poddan\w+(?:\s+(?:k|do))?|pán[ůa]\s+ze?"
                         r"|(?:domovsk\w+\s+(?:obec|obce|obci|list\w*|práv\w*|přísluš\w*)|příslušn\w+)(?:\s+(?:do|k|v|ve|z|ze))?)[\s:]+$", re.I)
PRIDAVNE = re.compile(r"\w*[scčš]k(?:ý|á|é|ého|ému|ém|ou|ých|ým|ými)\b")   # „Chlum“ v „Chlumský“ není obec
PUVOD = re.compile(r"\b(?:z|ze|od|do)\s+$")
ZAPOR = r"(?:nezemřel\w*|nežil\w*|nenalez\w*|nedolož\w*|nepotvrz\w*" \
        r"|není(?!\s+(?:jist|jasn|znám|uveden|označen|čiteln|ženat|vdan|\w+(?:em|ým|ou)\b))" \
        r"|nebyl\w*\s+(?:nalez|pokřtěn|pohřben|oddán))"
KONEC_VETY = r"[;,]|\.\s+(?=[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ])|\s–\s+(?=[^\W\d])"
# kmotr, svědek a odvod: osoba tam jen byla, bydliště to je, až když jiné není
HOST = re.compile(r"\b(?:[Kk]mot|[Ss]věd|[Oo]dved|[Oo]dvod)\w*(?:(?!,\s*(?!ve?\b|na\b|při\b)[^\W\dA-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ]{3,})[^;])*$")


def popreno(udaj, a, b):
    """Věta s místem něco popírá: „sňatek v Holicích nenalezen“, „kniha Holice ho nemá“. Poznámka za doloženým údajem místo
    neruší: „* 1801 Holice, nenalezen v rejstříku“, „* 1801 Holice (nedoloženo)“, „v Holicích (rodiče nenalezeni)“."""
    def zapor(text, a, b):
        od = max([m.end() for m in re.finditer(KONEC_VETY, text[:a])], default=0)
        za = re.search(KONEC_VETY, text[b:])
        do = b + za.start() if za else len(text)
        veta = text[od:do]
        if re.search(rf"\b{ZAPOR}", veta, re.I):
            return True
        if re.search(r"\b(?:knih(?:a|y|u|ou|ách)?\b|matri[kc](?!ář)|rejstřík)", veta, re.I) and re.search(r"\bnemá\b", veta):
            return True
        dolozeno = re.match(r"\s*[*†×~].*\d{4}", text[od:a])   # „sňatek v Holicích, nenalezen“ je zápor, „× 1801 Holice, nenalezen …“ ne
        return bool(re.match(r",\s*nenalezen", text[do:]) and not dolozeno)

    if re.match(rf"\s*možná\b[^;(]*\({ZAPOR}", udaj[udaj.rfind(";", 0, a) + 1:], re.I) and "(" in udaj[b:]:   # „možná pokřtěna v Holicích (nedoloženo)“ je jen domněnka
        return True
    # závorka je poznámka: větu kolem ní neovlivní, pro místo uvnitř platí obojí
    vne = re.sub(r"\([^()]*\)", lambda m: " " * len(m.group()), udaj)
    uvnitr = next((m for m in re.finditer(r"\([^()]*\)", udaj) if m.start() < a < m.end()), None)
    return zapor(vne, a, b) or bool(uvnitr and zapor(uvnitr.group()[1:-1], a - uvnitr.start() - 1, b - uvnitr.start() - 1))


def hrob(udaj, obec, e):
    """Kde je hrob: pojmenovaný hřbitov (mista.json: hrbitovy), starý hřbitov pro pohřby před rokem „do“ (hrbitov_stary),
    hřbitov obce (hrbitov), jinak obec."""
    rok = re.search(r"\b1[4-9]\d\d\b", udaj)
    stary = e.get("hrbitov_stary")
    for nazev, bod in (e.get("hrbitovy") or {}).items():
        if nazev in udaj:
            return f"{obec}, {nazev}", bod
    if stary and rok and int(rok.group()) < stary["do"]:
        return f"{obec}, {stary.get('nazev', 'starý hřbitov')}", stary["souradnice"]
    if e.get("hrbitov"):
        return f"{obec}, hřbitov", e["hrbitov"]
    return obec, (e["lat"], e["lon"])


def mapka_osoby(fakty, geo, fary=False, muz=True):
    """Značky mapky [{t: birth|home|marriage|death|grave, place, lat, lon, text}]; geo = [(obec, výraz, záznam z mista.json)]."""
    def obce(text):
        nalezy = sorted(((m.start(), m.end(), n, e) for n, rx, e in geo for m in rx.finditer(text)),
                        key=lambda h: (h[0], h[0] - h[1]))
        out, konec = [], -1
        for a, b, n, e in nalezy:
            pred = text[:a]
            if a < konec or (text[b:b + 1].isalpha() and PRIDAVNE.match(text, max(a, b - 2))):
                continue   # překryv: delší název vyhrává
            konec = b
            if MISTO_JINDE.search(pred) or (MISTO_CIZI.search(pred) and not (fary and FARA.search(pred))) or popreno(text, a, b):
                continue
            if pred.count("(") <= pred.count(")"):
                out.append((a, n, e))
        return out

    body = []
    def pridej(t, udaj, n, e, host=False):
        misto, (lat, lon) = hrob(udaj, n, e) if t == "grave" else (n, (e["lat"], e["lon"]))
        body.append(dict(t=t, place=misto, lat=lat, lon=lon, text=udaj, host=host))

    for udaj in (f.strip() for f in fakty):
        if JINA_OSOBA.match(udaj):
            continue
        t, m = next(((t, m) for t, rx in DRUHY for m in [rx.match(udaj)] if m), ("home", None))
        zacatek = m.end() if m else 0
        hits = obce(udaj)
        if t == "death" and re.search(r"\(pohř", udaj[:hits[0][0]] if hits else udaj):   # „† (pohřeb) 5. 4. 1850 Holice“
            t = "grave"
        # další sňatek uvnitř údaje: „tovaryš, × 1. 2. 1800 Holice, Anna“; za „syn Jan * 1770“ už jde o jiného člověka
        dalsi = [x for x in re.finditer(r"×", udaj) if x.start() >= zacatek]
        for i, x in enumerate(dalsi):
            konec = dalsi[i + 1].start() if i + 1 < len(dalsi) else len(udaj)
            pred = udaj[zacatek:x.start()]
            if re.search(r"[;,]\s*$", pred) and (t == "marriage" or not re.search(r"[*†]", pred)):
                h = next((h for h in hits if x.end() <= h[0] < konec), None)
                if h and not re.search(r"[,;]|[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ]", udaj[x.end():h[0]]) and not PUVOD.search(udaj[:h[0]]):
                    pridej("marriage", udaj, *h[1:])
        if dalsi:
            hits = [h for h in hits if h[0] < dalsi[0].start()]
        hits = [h for h in hits if not re.search(r"[*†]", udaj[zacatek:h[0]])]
        if t == "home":   # „syn Karla, sedláka v Holicích“ – bydliště rodičů, ne jeho
            rodice = re.search(r"[;,]\s*(?:syn|dcera|vnuk|vnučka)\b|\broz(?:ené|ená|\.)", udaj)
            videno = set()
            for a, n, e in hits:
                if n not in videno and not (rodice and a > rodice.start()):
                    videno.add(n)
                    pridej(t, udaj, n, e, bool(HOST.search(udaj[:a])))
            continue
        if t == "marriage":   # „× … Marie Nováková z Ostřetína“ – původ nevěsty, ne místo sňatku
            hits = [h for h in hits if not PUVOD.search(udaj[:h[0]])]
            # „× Jan Novák, kovář v Holicích“ – za jménem jde o bydliště manžela, tedy i její; u muže jen „děti v Holicích“
            doma = [h for h in hits if re.search(r"[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ].*\bve?\s+$", udaj[zacatek:h[0]])]
            hits = [h for h in hits if h not in doma]
            if doma and not hits and not re.search(r"\b(?:syn|dcer)", udaj):
                if not muz or re.search(r",\s*(?:děti\s+)?ve?\s+$", udaj[:doma[0][0]]):
                    pridej("home", udaj, *doma[0][1:])
        pohreb = re.search(r"\bpohřben[aoi]?\b", udaj)   # „† 1890 Holice, pohřben v Ostřetíně“
        po = [h for h in hits if pohreb and h[0] > pohreb.end() and ";" not in udaj[pohreb.end():h[0]]]
        if t == "death" and po:
            pridej("grave", udaj, *po[0][1:])
            hits = [h for h in hits if h[0] < pohreb.start()]
        elif t == "grave" and po:
            hits = po
        if t in ("birth", "death", "grave"):   # „† 1850 Ostřetín, kovář z Holic“ – odkud byl, ne kde zemřel
            hits = [h for h in hits if not PUVOD.search(udaj[:h[0]])]
        if t in ("birth", "death"):   # za středníkem je už jiná věc: „† 1850 X; zápis uvádí narození v Y“
            za = [re.sub(r"\([^()]*\)", "", udaj[:h[0]]).rpartition(";") for h in hits]
            hits = [h for h, (_, strednik, veta) in zip(hits, za) if not strednik or t == "birth" and re.search(r"křest|pokřt", veta)]
        if hits:
            pridej(t, udaj, *hits[0][1:])
    jinde = any(x["t"] == "home" and not x["host"] for x in body)
    return [{k: v for k, v in x.items() if k != "host"} for x in body if not (x["host"] and jinde)]


def muze_zit(p, letos):
    """Bez úmrtí a narozen před méně než 100 lety (nebo rodiče a prarodiče bez roku) – mapka se neukáže."""
    y = p["y"] or ""
    if p["note"].startswith("Žijící"):
        return True
    m = re.match(r"\s*\*\D*(\d{4})\s*–\s*(\d{4})", y)   # „* 1930–1935“ je nejistý rok narození, ne úmrtí
    rozsah_narozeni = m and int(m[2]) - int(m[1]) <= 15
    if "†" in y or (re.search(r"–(?!\s*po\b)\D*\d{4}", y) and not rozsah_narozeni) \
            or any(re.match(r"\s*(?:†|zemřela?\b(?!\s+(?:mu|jí|otec|matka|manžel|syn|dcera))|padl\b)", f) for f in p["facts"]):
        return False
    roky = [int(r) for r in re.findall(r"\b[12]\d{3}\b", y)]
    return letos - max(roky) < 100 if roky else p["gen"] <= 2


def gen(k):
    return k.bit_length() - 1


def relation(k):
    g, male = gen(k), (k % 2 == 0)
    if g == 0:
        return "výchozí osoba rodokmenu"
    if g == 1:
        return "otec" if male else "matka"
    base = "dědeček" if male else "babička"
    if g <= 5:
        return "pra" * (g - 2) + base
    return f"{'předek' if male else 'předkyně'} v {g}. generaci ({'pra' * (g - 2)}{base})"


def placeholder(p):
    return p["n"].startswith(("otec neuveden", "matka neuvedena")) or p["n"] in ("", "?")


def magick_bin():   # ImageMagick 7 (magick), jinak 6 (convert) – ten ale ne na Windows, tam je convert.exe jiný program
    return shutil.which("magick") or (os.name != "nt" and shutil.which("convert")) or None


def size(path):
    w, h = subprocess.run([magick_bin(), path + "[0]", "-format", "%w %h", "info:"],
                          capture_output=True, text=True, check=True).stdout.split()
    return int(w), int(h)


def draw_boxes(src, dst, boxes, small):
    """Kopie výřezu v plném rozlišení s nakreslenými rámečky (pokud má stejný poměr stran jako webový výřez,
    na kterém se rámečky měřily). Vrací False, pak se kopíruje bez rámečků."""
    if not os.path.exists(small) or not magick_bin():
        return False
    (W, H), (w, h) = size(src), size(small)
    if abs(W / H - w / h) > 0.015 * (w / h):
        return False
    sw = max(4, round(W / 450))
    cmd = [magick_bin(), src, "-fill", "none", "-stroke", "#d7302a", "-strokewidth", str(sw)]
    for x0, y0, x1, y1 in boxes:
        cmd += ["-draw", f"rectangle {x0 * W:.0f},{y0 * H:.0f},{x1 * W:.0f},{y1 * H:.0f}"]
    subprocess.run(cmd + ["-quality", "90", dst], check=True, env={**os.environ, "MAGICK_THREAD_LIMIT": "1"})
    return True


def stable_slugs(P, SAME):
    """Adresy osob {číslo: slug}; jednou přidělenou adresu drží data/adresy.json, ať staré odkazy nevedou jinam."""
    path = os.path.join(DATA, "adresy.json")
    stored = {int(k): v for k, v in jload("adresy.json", {}).items()}
    people = [k for k in sorted(P) if not placeholder(P[k]) and k not in SAME]
    slugs, used = {}, set(stored.values())
    for k in people:
        if k in stored:
            slugs[k] = stored[k]
            base = slugify(P[k]["n"])
            if base and not stored[k].startswith(base):
                print(f"Pozn.: osoba {k} ({P[k]['n']}) má dál adresu /osoba/{stored[k]}/ – novou dostane po smazání "
                      f"řádku \"{k}\" v data/adresy.json (staré odkazy pak oprav)")
    for k in people:
        if k in slugs:
            continue
        p = P[k]
        yv = (p.get("y") or "").strip()
        ys = [] if yv.startswith(("?", "†")) else re.findall(r"\d{4}", yv)   # rok úmrtí do adresy nedávat
        s = slugify(p["n"] + (" " + ys[0] if ys else ""))
        if s in used or not s:
            s = f"{s}-{k}"
        used.add(s)
        slugs[k] = stored[k] = s
    if stored != {int(k): v for k, v in jload("adresy.json", {}).items()}:
        write(path, json.dumps({str(k): v for k, v in sorted(stored.items())}, ensure_ascii=False, indent=1) + "\n")
    return slugs


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def login_files(cfg):
    """Přihlašovací brána: otázka na webu, na serveru (nginx i Netlify) jen otisk odpovědi (SHA-256).
    Stejný otisk spočítá přihlašovací stránka a uloží ho do cookie – samotná odpověď se nikam neukládá."""
    login = cfg.get("prihlaseni") or {}
    answer = norm_answer(str(login.get("odpoved", "")))   # i číslo („1923“ bez uvozovek)
    tpl = open(os.path.join(WEB, "prihlaseni.sablona.html"), encoding="utf-8").read()
    if "rodokmen:" not in tpl:   # stará šablona (do 0.4.0) ukládá do cookie odpověď – s novou bránou by se nikdo nepřihlásil
        sys.exit("CHYBA: web/ má starou šablonu přihlášení. Aktualizujte projekt: python3 -I <skill>/tools/novy_projekt.py <složka projektu>")
    contact = cfg.get("kontakt") or {}
    hint = ""
    if contact.get("email"):
        hint = (f'Neznáte odpověď? Napište {html.escape(contact.get("jmeno", ""))} na '
                f'<a href="mailto:{html.escape(contact["email"])}">{html.escape(contact["email"])}</a>.')
    page = (tpl.replace("{{NAZEV}}", html.escape(cfg.get("nazev", "Rodokmen")))
               .replace("{{UVOD}}", html.escape(login.get("uvod", "Tenhle web je jen pro rodinu a příbuzné.")))
               .replace("{{OTAZKA}}", html.escape(login.get("otazka", "Odpověď na rodinnou otázku")))
               .replace("{{NAPOVEDA}}", hint))
    write(os.path.join(WEB, "public", "prihlaseni.html"), page)

    edge = os.path.join(WEB, "netlify", "edge-functions", "brana.js")
    if answer:
        digest = hashlib.sha256(("rodokmen:" + answer).encode()).hexdigest()
        nginx_map = f'  "{digest}" 1;'
        write(edge, open(os.path.join(WEB, "netlify", "brana.sablona.js"), encoding="utf-8").read().replace("{{HASH}}", digest))
    else:   # bez přihlášení – web je otevřený
        nginx_map = "  default 1;"
        if os.path.exists(edge):
            os.remove(edge)
    nginx = open(os.path.join(WEB, "nginx.sablona.conf"), encoding="utf-8").read()
    if not answer:   # otevřený web: default 0 v mapě přihlášení nahradí default 1 (dva default nginx odmítne)
        nginx = re.sub(r"(map \$cookie_rodokmen \$rodokmen_ok \{.*?)\n *default 0;", r"\1", nginx, count=1, flags=re.S)
    nginx = nginx.replace("{{ODPOVED}}", nginx_map)
    write(os.path.join(WEB, "nginx.conf"), nginx)
    apache_tpl = os.path.join(WEB, "apache.sablona.htaccess")
    if os.path.exists(apache_tpl):   # projekt ze starší šablony ho nemá – vznikne po aktualizaci projektu
        brana = ("# bez cookie s otiskem odpovědi → 401 a přihlašovací stránka\n"
                 f"RewriteCond %{{HTTP_COOKIE}} !(?:^|;\\s*)rodokmen={digest}(?:;|$)\n"
                 "RewriteRule ^ - [R=401,L]") if answer else "# otevřený web (prihlaseni.otevreny) – bez brány"
        write(os.path.join(WEB, "apache.htaccess"),
              open(apache_tpl, encoding="utf-8").read().replace("{{BRANA}}", brana))
    cloudflare_files(cfg, digest if answer else "")
    return bool(answer)


def cloudflare_files(cfg, digest):
    """Brána pro Cloudflare (web/cloudflare/worker.js) a web/wrangler.jsonc pro `npm run nasadit-cloudflare`."""
    tpl = os.path.join(WEB, "cloudflare", "worker.sablona.js")
    if not os.path.exists(tpl):
        return
    # Adresa https://<web>.<nazev>.workers.dev: cloudflare.nazev = subdoména účtu (jedna na účet, zakládá ji
    # nasadit_cloudflare.mjs), cloudflare.web = název webu na účtu (výchozí „rodokmen“; druhý projekt na stejném
    # účtu musí mít jiný, jinak by první web přepsal).
    cf = cfg.get("cloudflare") or {}
    for pole, priklad in (("nazev", "novakovi"), ("web", "rodokmen-dvorakovi")):
        hodnota = (cf.get(pole) or "").strip()
        if hodnota and not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,48}[a-z0-9])?", hodnota):
            sys.exit(f"CHYBA: cloudflare.{pole} v data/web.json „{hodnota}“ nejde použít – jen malá písmena bez diakritiky, "
                     f"číslice a pomlčky (nejvýš 50 znaků), např. „{priklad}“.")
    web_nazev = (cf.get("web") or "").strip() or "rodokmen"
    worker = (open(tpl, encoding="utf-8").read().replace("{{HASH}}", digest)
              .replace("{{OTEVRENY}}", "false" if digest else "true"))
    write(os.path.join(WEB, "cloudflare", "worker.js"), worker)
    wrangler = {
        "name": web_nazev,
        "main": "cloudflare/worker.js",
        "compatibility_date": "2026-10-01",
        "workers_dev": True,      # adresa https://<web>.<subdoména>.workers.dev
        "preview_urls": False,    # bez zvláštních adres pro jednotlivé verze
        "assets": {"directory": "./dist", "binding": "ASSETS", "run_worker_first": True,
                   "not_found_handling": "404-page"},
    }
    write(os.path.join(WEB, "wrangler.jsonc"),
          "// Vyrábí tools/export_web.py – ručně neupravovat. Nasazení: npm run nasadit-cloudflare.\n"
          + json.dumps(wrangler, ensure_ascii=False, indent=2) + "\n")


def main():
    ns = load_people()
    P, LINES, SIDE, ISSUES = ns["P"], ns["LINES"], ns["SIDE"], ns["ISSUES"]
    if 1 not in P:
        sys.exit("V data/osoby.py chybí výchozí osoba (číslo 1).")
    SAME = ns["SAME"]                       # alias Kekulé → kanonické Kekulé (předek v rodokmenu vícekrát)
    cfg = jload("web.json", {})
    # web.json "puvodni_jmena": true → jméno osoby v původních tvarech ze zápisů (pole zap v osoby.py, „Nowakin / Nováková“);
    # jinak dnešní podoba n. Adresa stránky (slug) je vždy podle n.
    puvodni = lambda p: " / ".join(p["zap"]) if cfg.get("puvodni_jmena") and p.get("zap") else p["n"]
    login = cfg.get("prihlaseni") or {}
    if "--nasazeni" in sys.argv and not norm_answer(str(login.get("odpoved", ""))) and not login.get("otevreny"):
        if str(login.get("odpoved", "")).strip():
            sys.exit("CHYBA: odpověď na přihlašovací otázku musí obsahovat písmena nebo číslice z latinky "
                     "(azbuka a samotné symboly nejdou, diakritika nevadí). Zvolte s uživatelem jinou odpověď.")
        sys.exit("CHYBA: v data/web.json není odpověď na přihlašovací otázku – web by byl otevřený komukoli.\n"
                 "Nastavte prihlaseni.odpoved, nebo (jen když to opravdu chcete) prihlaseni.otevreny: true.")
    docs_cfg = jload("dokumenty.json", [])
    recs = {r["key"]: r for r in record_rows()}
    stories = person_stories()

    slugs = stable_slugs(P, SAME)
    for a, c in list(SAME.items()):
        if c not in slugs:   # hlavní osoba je zástupná (bez jména) nebo chybí – alias nemá kam ukazovat
            print(f"POZOR: SAME {a} -> {c} – osoba {c} je zástupná nebo chybí, alias vynechávám (oprav data/osoby.py)")
            del SAME[a]
            continue
        slugs[a] = slugs[c]
    aliases_of = {}
    for a, c in SAME.items():
        aliases_of.setdefault(c, []).append(a)

    def line_of(k):
        g = gen(k)
        return k >> (g - 3) if g >= 3 else None

    people = {}
    for k, p in sorted(P.items()):
        if k not in slugs or k in SAME:
            continue
        path, c = [], k
        while c >= 1:
            path.append(slugs.get(c))
            c //= 2
        people[slugs[k]] = dict(
            k=k, slug=slugs[k], name=puvodni(p), modern=p["n"], zap=p.get("zap", []), y=p.get("y", ""), years=years(p.get("y")), st=p.get("st", "unk"),
            status=STATUS.get(p.get("st"), ""), gen=gen(k), sex="M" if k == 1 and p.get("sex", "M") == "M" or k > 1 and k % 2 == 0 else "F",
            rel=relation(k), line=line_of(k), facts=p.get("f", []), note=p.get("note", ""),
            story=stories.get(k, ("", ""))[1], records=[r for r in p.get("r", []) if r in recs],
            father=slugs.get(2 * k), mother=slugs.get(2 * k + 1),
            fatherUnknown=(2 * k in P and placeholder(P[2 * k])), motherUnknown=(2 * k + 1 in P and placeholder(P[2 * k + 1])),
            child=slugs.get(k // 2) if k > 1 else None, spouse=slugs.get(k ^ 1) if k > 1 else None,
            family=None, ownFamily=None, path=path,
            side=[dict(name=s["n"], text=s.get("t", ""), records=[r for r in s.get("r", []) if r in recs]) for s in SIDE if s["k"] == k],
            docs=[dict(img=d["img"], caption=d.get("popis", ""), set=d.get("sada", "")) for d in docs_cfg if k in d.get("osoby", [])],
            children=[slugs[c] for c in [k // 2] + [a // 2 for a in aliases_of.get(k, [])] if k > 1 and c in slugs],
            also=[dict(k=a, rel=relation(a), line=line_of(a), child=slugs.get(a // 2)) for a in aliases_of.get(k, [])],
        )
        if aliases_of.get(k):
            for a in aliases_of[k]:
                people[slugs[k]]["records"] = list(dict.fromkeys(people[slugs[k]]["records"] + [r for r in P.get(a, {}).get("r", []) if r in recs]))
            people[slugs[k]]["facts"] = [f for f in people[slugs[k]]["facts"] if not f.startswith("TÁŽ OSOBA")]

    families = {}
    for k in sorted(P):
        f, m = 2 * k, 2 * k + 1
        if k not in slugs or k in SAME or (f not in slugs and m not in slugs):
            continue
        fs, ms = slugs.get(f), slugs.get(m)
        fid = "-a-".join(x for x in (fs, ms) if x) if fs and ms else (fs or ms) + "-rodina"
        surname = ((P[m]["n"].split() or [""])[-1] if m in P else "").strip("()?")   # i zástupná matka bez jména
        mfacts = [x for x in P.get(f, {}).get("f", []) + P.get(m, {}).get("f", []) if x.startswith("×")]
        nesezdani = [x for x in P.get(f, {}).get("f", []) + P.get(m, {}).get("f", []) if "nesezdán" in x and not x.startswith("×")]
        fsur = ((P[f]["n"].split() or [""])[-1] if f in P else "").strip("()?")
        mfirst = (P[m]["n"].split() or [""])[0] if m in P else ""
        jmenuje = [x for x in mfacts if (x in P.get(m, {}).get("f", []) and fsur and fsur[:5] in x)
                   or (x in P.get(f, {}).get("f", []) and mfirst and mfirst[:4] in x)]
        marriage = nesezdani or [x for x in mfacts if surname and surname[:5] in x] or jmenuje \
            or [x for x in mfacts if not re.match(r"×\s*\d\)", x)]
        frec = P.get(f, {}).get("r", []) + P.get(m, {}).get("r", [])
        child_rec = [r for r in P[k].get("r", []) if r in recs and recs[r]["kind"] == "N"]
        rlist = [r for r in dict.fromkeys(frec) if r in recs and recs[r]["kind"] == "O"] + child_rec
        if fid in families:   # stejný pár potkán dvakrát (předek v rodokmenu vícekrát) – jedna rodina, víc dětí
            fam = families[fid]
            fam["children"].append(slugs[k])
            fam["records"] = list(dict.fromkeys(fam["records"] + rlist))
            fam["side"] += people[slugs[k]]["side"]
        else:
            families[fid] = dict(id=fid, father=fs, mother=ms, fatherUnknown=f in P and placeholder(P[f]),
                                 child=slugs[k], children=[slugs[k]], marriage=marriage, records=rlist,
                                 line=line_of(f) if f in P else line_of(m), gen=gen(f), side=list(people[slugs[k]]["side"]))
        people[slugs[k]]["family"] = fid
        for x in (fs, ms):
            if x:
                people[x]["ownFamily"] = fid

    refs = {}
    for s, p in people.items():
        for r in p["records"] + [r for e in p["side"] for r in e["records"]]:
            refs.setdefault(r, []).append(s)
    hl = jload("zvyrazneni.json", {})
    prep = jload("prepisy.json", {})
    records = []
    for key, r in recs.items():
        r = dict(r)
        r["boxes"] = hl.get(key, {}).get("boxes", [])
        tr = prep.get(key, {})
        r["orig"], r["cs"] = tr.get("orig", ""), tr.get("cs", "")
        r["kindName"] = KINDS.get(r["kind"], r["kind"])
        r["people"] = list(dict.fromkeys(refs.get(key, [])))
        records.append(r)

    lines = {}
    for k, (name, desc) in sorted(LINES.items()):
        if k not in LINE_COLORS:
            continue
        members = [(p["k"], p) for p in people.values() if p["line"] == k]
        members += [(a["k"], p) for p in people.values() for a in p["also"] if a["line"] == k]
        members.sort(key=lambda x: x[0])
        ls = slugify(name)
        if ls in lines:   # dva rody stejného jména (např. Novákové z obou stran) – jinak by jeden tiše zmizel
            print(f"POZOR: rody {lines[ls]['k']} a {k} mají stejný název „{name}“ – rozliš je v LINES (data/osoby.py)")
            ls = f"{ls}-{k}"
        lines[ls] = dict(k=k, slug=ls, name=name, desc=desc, color=LINE_COLORS[k],
                                    root=slugs.get(k), people=[p["slug"] for _, p in members],
                                    gens={p["slug"]: gen(kk) for kk, p in members})
    lines = {s: l for s, l in lines.items() if l["root"]}
    for p in people.values():
        p["lineSlug"] = next((l["slug"] for l in lines.values() if l["k"] == p["line"]), None)

    places = []
    for name, e in jload("mista.json", {}).items():
        if "lat" not in e:
            continue
        rx = re.compile(e.get("re") or re.escape(name))
        hits = [p for p in people.values() if zil_v(vlastni_text(p["facts"], p["sex"] == "M"), rx, cfg.get("mapa_fary") is True) and any(vlastni_zminka(rx, f) for f in p["facts"])]
        byline = {}
        for p in sorted(hits, key=lambda p: p["k"]):
            byline.setdefault(p["line"] or 0, []).append(p["slug"])
        if e.get("hypoteza"):
            byline = {e.get("rod", 0): []}
        if not byline:
            continue
        yrs = [int(y) for p in hits for y in re.findall(r"\b1[4-9]\d\d\b", p["y"] or "")]
        slug = slugify(name)
        timeline = [] if e.get("hypoteza") else [
            dict(slug=p["slug"], line=p["line"] or 0, life=life(p["y"]), events=[place_event(f) for f in p["facts"] if vlastni_zminka(rx, f)])
            for p in hits]
        for p in hits:
            p.setdefault("places", []).append(dict(slug=slug, name=name))
        places.append(dict(name=name, slug=slug, lat=e["lat"], lon=e["lon"], lines=[dict(k=k, people=v) for k, v in sorted(byline.items())],
                           years=[min(yrs), max(yrs)] if yrs else None, hypothesis=bool(e.get("hypoteza")), timeline=timeline,
                           page=e.get("stranka", slug)))

    mista = jload("mista.json", {})
    place_links = [(mista[pl["name"]].get("re") or re.escape(pl["name"]),
                    f"/stranka/{pl['page']}/" if os.path.exists(os.path.join(DATA, "stranky", pl["page"] + ".md")) else f"/misto/{pl['slug']}/",
                    pl["name"])
                   for pl in places]
    for p in people.values():   # obec v příběhu osoby se dá prokliknout (první zmínka)
        if p["k"] in stories:
            p["story"] = story_html(autolink(stories[p["k"]][0], {}, place_links))

    geo = [(name, re.compile(e.get("re") or re.escape(name)), e) for name, e in jload("mista.json", {}).items()
           if "lat" in e and not e.get("hypoteza")]
    letos = datetime.date.today().year
    for p in people.values():
        p["pins"] = [] if muze_zit(p, letos) else mapka_osoby(p["facts"], geo, cfg.get("mapa_fary") is True, p["sex"] == "M")

    known = [p for p in people.values() if p["k"] > 1]
    stats = dict(ancestors=len(known), documented=sum(p["st"] == "doc" for p in known), records=len(records),
                 generations=max(p["gen"] for p in people.values()) + 1)
    hypotheses = [dict(line=h.get("rod"), title=h.get("nadpis", "Hypotéza"), text=h.get("text", ""),
                       items=[dict(name=x[0], text=x[1]) for x in h.get("polozky", [])
                              if isinstance(x, (tuple, list)) and len(x) == 2],
                       records=[r for r in h.get("zaznamy", []) if r in recs])
                  for h in ns["HYPOTEZY"] if isinstance(h, dict)]   # jiný zápis hlásí kontrola.py

    has_story = os.path.exists(os.path.join(DATA, "pribeh.md"))
    public_cfg = {k: v for k, v in cfg.items() if k != "prihlaseni"}
    public_cfg["maPribeh"] = has_story
    site = dict(config=public_cfg, places=places, root=slugs[1], aliases={a: slugs[a] for a in SAME}, people=people,
                families=families, records=records, lines=lines,
                issues=[dict(title=i, text="") if isinstance(i, str) else dict(title=i[0], text=i[1]) for i in ISSUES
                        if isinstance(i, str) or (isinstance(i, (tuple, list)) and len(i) == 2)],   # jiné hlásí kontrola.py
                stats=stats, hypotheses=hypotheses,
                docs=[dict(img=d["img"], caption=d.get("popis", ""), set=d.get("sada", ""), people=[slugs[k] for k in d.get("osoby", []) if k in slugs])
                      for d in docs_cfg if os.path.exists(os.path.join(VYREZY, d["img"] + ".jpg"))])

    write(os.path.join(WEB, "src", "data", "site.json"), json.dumps(site, ensure_ascii=False, indent=1))
    gen_dir = os.path.join(WEB, "src", "generated")
    tree = strom_cas.tree_data(P, ns["SIDE"], slugs, people, recs, slugify)
    write(os.path.join(gen_dir, "strom.json"), json.dumps(tree, ensure_ascii=False, separators=(",", ":")))
    places_rx = [(name, re.compile(e.get("re") or re.escape(name))) for name, e in jload("mista.json", {}).items()]
    cas, _, _ = strom_cas.timeline_data(tree, people, recs, places_rx)
    hist = jload("historie.json", {})
    dejiny = [{k: v for k, v in e.items() if v not in ("", None, [])} for e in (hist.get("udalosti", []) if isinstance(hist, dict) else [])]
    def region(e):   # oblast obce pro dějinné události: sk / morava / cechy (podle kraje v odpovědi OpenStreetMap)
        t = " ".join(str(e.get(k, "")) for k in ("osm", "dotaz"))
        if re.search(r"Slovensk", t):
            return "sk"
        return "morava" if re.search(r"Jihomoravský|Olomoucký|Zlínský|Moravskoslezský", t) else "cechy"
    oblasti = {name: region(e) for name, e in jload("mista.json", {}).items()}
    write(os.path.join(gen_dir, "cas.json"), json.dumps(dict(osoby=cas, dejiny=dejiny, mista=oblasti), ensure_ascii=False, separators=(",", ":")))
    for src, dst in (("archivni_dotazy.md", "dotazy.md"), ("research_log.md", "denik.md"), ("zajimavosti.md", "zajimavosti.md"),
                     ("rodina_a_archiv.md", "rodina_a_archiv.md"), ("otazky_vypraveni.md", "otazky_vypraveni.md")):
        path = os.path.join(DATA, src)
        text = open(path, encoding="utf-8-sig").read() if os.path.exists(path) else ""
        text = strip_comments(re.sub(r"^# .*\n", "", text, count=1))
        if src == "research_log.md":   # řádky za přerušením tabulky potřebují novou hlavičku, jinak splynou v jeden odstavec
            hlava = re.search(r"^\|[^\n]*\n\|[-| :]+\|\n", text, re.M)
            if hlava:
                text = re.sub(r"(?m)^(?!\|)(.*)\n(?=\|(?! # \|))", lambda m: f"{m[1]}\n\n{hlava[0]}", text)
        if src == "zajimavosti.md":
            text = autolink(text, people, [(e.get("re") or re.escape(n), f"/stranka/{e.get('stranka', slugify(n))}/", n)
                                           for n, e in jload("mista.json", {}).items()
                                           if os.path.exists(os.path.join(DATA, "stranky", e.get("stranka", slugify(n)) + ".md"))])
        write(os.path.join(gen_dir, dst), text)
    story = os.path.join(DATA, "pribeh.md")
    if has_story:   # obce v příbězích rodů se dají prokliknout jako v příbězích osob; hlavička (---) beze změny
        text = strip_comments(open(story, encoding="utf-8-sig").read())
        head = re.match(r"---\n.*?\n---\n", text, re.S)
        head = head.group(0) if head else ""
        write(os.path.join(gen_dir, "pribeh.md"), head + autolink(text[len(head):], {}, place_links))
    else:
        write(os.path.join(gen_dir, "pribeh.md"), "---\ntitle: Příběh\nlead: ''\n---\n")
    pages_dir, pages_gen = os.path.join(DATA, "stranky"), os.path.join(gen_dir, "stranky")
    os.makedirs(pages_gen, exist_ok=True)
    page_files = sorted(f for f in os.listdir(pages_dir) if f.endswith(".md")) if os.path.isdir(pages_dir) else []
    for f in os.listdir(pages_gen):
        if f not in page_files:
            os.remove(os.path.join(pages_gen, f))
    zaznamy = jload("zaznamy.json", [])
    page_texts = {f[:-3]: open(os.path.join(pages_dir, f), encoding="utf-8-sig").read() for f in page_files}
    write(os.path.join(gen_dir, "grunty.json"), json.dumps(grunty.overview(page_texts, zaznamy, cfg.get("stranky_k_rodum", {})), ensure_ascii=False))
    for f in page_files:
        write(os.path.join(pages_gen, f), strip_comments(grunty.with_records(page_texts[f[:-3]], zaznamy)))
        img_src = os.path.join(ROOT, "dokumenty", "stranky", f[:-3])
        if os.path.isdir(img_src):
            img_dst = os.path.join(WEB, "public", "stranky", f[:-3])
            os.makedirs(img_dst, exist_ok=True)
            for im in os.listdir(img_src):
                s, d = os.path.join(img_src, im), os.path.join(img_dst, im)
                if not os.path.exists(d) or os.path.getmtime(s) > os.path.getmtime(d):
                    shutil.copy2(s, d)

    hrefs = os.path.join(gen_dir, "fan_hrefs.json")
    json.dump({k: f"/osoba/{s}/" for k, s in slugs.items()}, open(hrefs, "w", encoding="utf-8", newline="\n"))
    subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(TOOLS, "fan_chart.py"),
                    os.path.join(gen_dir, "fan.svg"), "--web", hrefs], check=True, capture_output=True)

    gated = login_files(cfg)

    copied = 0
    # rámečky už nakreslené do public/zdroje (klíč → rámečky): překreslit jen snímky, jejichž rámečky se změnily.
    # Dřív se po každé změně data/zvyrazneni.json (každý ramecek.py) překreslovaly všechny plné snímky s rámečky
    # (stovky velkých skenů přes ImageMagick, export trval minuty). Evidence je mimo public/, na web nejde.
    nakresleno_json = os.path.join(WEB, ".ramecky_zdroju.json")
    try:
        nakresleno = json.load(open(nakresleno_json, encoding="utf-8"))
    except (OSError, ValueError):
        nakresleno = None
    if not isinstance(nakresleno, dict):
        nakresleno = None   # evidence chybí, je poškozená nebo cizí: první běh, rozhoduje čas změny zvyrazneni.json
    prvni_evidence = nakresleno is None
    nakresleno = nakresleno or {}
    zv = os.path.join(DATA, "zvyrazneni.json")
    hl_mtime = os.path.getmtime(zv) if os.path.exists(zv) else 0

    def obrazek(sub, key, src, dst, boxes):
        if not (sub == "zdroje" and boxes and draw_boxes(src, dst, boxes, os.path.join(VYREZY, key + ".jpg"))):
            shutil.copy2(src, dst)
        return sub, key, boxes

    prace, zarazeno = [], set()
    try:
        for sub, src_dir in (("img", VYREZY), ("zdroje", ZDROJE)):
            dst_dir = os.path.join(WEB, "public", sub)
            os.makedirs(dst_dir, exist_ok=True)
            for key in list(recs) + [d["img"] for d in docs_cfg] + ([cfg["uvod"]["foto"]] if cfg.get("uvod", {}).get("foto") else []):
                src = os.path.join(src_dir, key + ".jpg")
                dst = os.path.join(dst_dir, key + ".jpg")
                if not os.path.exists(src):
                    continue
                boxes = hl.get(key, {}).get("boxes", []) if sub == "zdroje" else []
                stale = not os.path.exists(dst) or os.path.getmtime(src) > os.path.getmtime(dst)
                if sub == "zdroje" and not stale:
                    # bez evidence nevíme, co je nakresleno: jako dřív rozhoduje, zda se zvyrazneni.json změnilo po snímku
                    stale = (bool(boxes) and hl_mtime > os.path.getmtime(dst)) if prvni_evidence \
                        else nakresleno.get(key, []) != boxes
                if stale:
                    if dst not in zarazeno:
                        zarazeno.add(dst)
                        prace.append((sub, key, src, dst, boxes))
                elif sub == "zdroje":
                    nakresleno[key] = boxes
        with ThreadPoolExecutor(os.cpu_count() or 4) as pool:
            for ukol in as_completed([pool.submit(obrazek, *p) for p in prace]):
                sub, key, boxes = ukol.result()
                copied += 1
                if sub == "zdroje":
                    nakresleno[key] = boxes   # až po úspěšném nakreslení nebo zkopírování
    finally:   # i po pádu uložit, co už je hotové; zápis přes dočasný soubor, aby nezůstala půlka
        tmp = nakresleno_json + ".tmp"
        write(tmp, json.dumps(nakresleno, ensure_ascii=False, sort_keys=True))
        os.replace(tmp, nakresleno_json)
    print(f"{len(people)} osob, {len(families)} rodin, {len(records)} zápisů, {len(lines)} rodů, {len(places)} míst; "
          f"zkopírováno {copied} obrázků; přihlášení {'zapnuté' if gated else 'VYPNUTÉ (web je otevřený)'}")

    # odkazy v textech, které nikam nevedou (adresa osoby se změní třeba doplněním roku narození: jan-novak → jan-novak-1798)
    targets = dict(osoba=people, zdroj=recs, rod=lines, rodina=families)
    texts = {f: open(os.path.join(gen_dir, f), encoding="utf-8").read() for f in ("pribeh.md", "zajimavosti.md", "rodina_a_archiv.md")}
    texts.update({f"stranky/{f}": open(os.path.join(pages_gen, f), encoding="utf-8").read() for f in page_files})
    texts["web.json"] = json.dumps(cfg, ensure_ascii=False)
    texts["osoby.py (hypotézy)"] = json.dumps(hypotheses, ensure_ascii=False)
    texts["pribehy_osob.md"] = "\n".join(md for md, _ in stories.values())
    pribehy_py = os.path.join(ROOT, "tools", "pribehy.py")
    if os.path.exists(pribehy_py):
        import importlib.util
        spec = importlib.util.spec_from_file_location("pribehy", pribehy_py)
        pribehy = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(pribehy)
        for k, n in pribehy.stale(P, SIDE):
            print(f"POZOR: příběh osoby {k} ({n}) neodpovídá datům – zkontroluj ho, pak tools/pribehy.py otisk {k}")
    for s in grunty.stale(P, zaznamy, cfg.get("stranky_k_osobam", {})):
        print(f"POZOR: text stránky domu {s} neodpovídá datům – zkontroluj ho (tools/grunty.py zapisy {s}), pak tools/grunty.py otisk {s}")
    broken = [(f, m.group(0)) for f, t in texts.items()
              for m in re.finditer(r"/(osoba|zdroj|rod|rodina)/([^/\s)\"'#?<>\]]+)", t) if m.group(2) not in targets[m.group(1)]]
    for f, link in dict.fromkeys(broken):
        print(f"POZOR: nefunkční odkaz {link}/ v {f} – oprav ho (adresy stránek jsou ve web/src/data/site.json)")
    # hledá se v dokumenty/, ne ve web/public/: tam zůstávají kopie z dřívějška a chybějící originál by zakryly
    missing = [(f, m.group(1)) for f, t in texts.items()
               for m in re.finditer(r"[\"'(](/stranky/[^\s\"'()<>?#]+\.\w+)", t)
               if not os.path.exists(os.path.join(ROOT, "dokumenty", *unquote(m.group(1)).strip("/").split("/")))]
    for f, link in dict.fromkeys(missing):
        print(f"POZOR: chybí soubor {link} v {f} – patří do dokumenty{link}")

    # stránky Statistiky a Domy se počítají z hotového site.json
    sys.path.insert(0, TOOLS)
    import statistiky, domy_export
    statistiky.main()
    domy_export.main()


if __name__ == "__main__":
    main()
