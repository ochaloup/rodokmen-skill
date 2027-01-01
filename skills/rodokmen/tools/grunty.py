#!/usr/bin/env python3
"""Stránky gruntů (data/stranky/*.md): seznam zápisů o domě a hlídání zastaralého textu.

Stránka domu má za hlavičkou značku <!-- dum: <začátek jména vsi> | <čp.>[, <čp.>] otisk:xxxxxxxxxx -->.
Export webu podle ní před oddíl „Prameny“ sám vloží seznam zápisů, které dům jmenují, a stránku dá do rozcestníku /grunty/.
Otisk shrnuje tyto zápisy a osoby, které na stránku odkazují z web.json (stranky_k_osobam).

Použití:
  grunty.py stav                 stránky, jejichž data se od poslední kontroly textu změnila
  grunty.py zapisy <stránka>     zápisy, které dům jmenují; hvězdička = v textu stránky chybí
  grunty.py otisk <stránka> …    po kontrole textu zapíše aktuální otisk (all = všem)
"""
import hashlib, json, os, re, sys
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
PAGES = os.path.join(DATA, "stranky")
MARK = re.compile(r"<!--\s*dum:\s*(.+?)\s*\|\s*(\d+(?:\s*,\s*\d+)*)\s*(?:otisk:([0-9a-f]+)\s*)?-->")


def house_rx(ves, cisla):
    cp = "|".join(re.split(r"\s*,\s*", cisla))
    return re.compile(rf"\b(?:{ves})\w*(?:\s*\([^)]{{0,40}}\))?(?:,?\s*v domě)?,?\s*\(?čp\.\s*(?:{cp})(?!\d)")


def sort_key(z):
    d = str(z.get("datum") or "")
    rok = re.search(r"(?<!\d)1[5-9]\d\d(?!\d)", d)
    den = re.match(r"(\d+)\.\s*(\d+)\.", d)
    return (int(rok[0]) if rok else 9999, int(den[2]) if den else 0, int(den[1]) if den else 0, z["klic"])


def records(text, zaznamy):
    """Zápisy, které dům jmenují v názvu nebo shrnutí, podle data."""
    m = MARK.search(text)
    if not m:
        return []
    rx, ves, cp = house_rx(m[1], m[2]), re.compile(rf"\b(?:{m[1]})"), re.compile(rf"čp\.\s*(?:{'|'.join(re.findall(r'[0-9]+', m[2]))})(?!\d)")
    return sorted((z for z in zaznamy if rx.search(f"{z.get('nazev', '')}. {z.get('shrnuti', '')}".replace("*", ""))
                   or (ves.search(z["nazev"]) and cp.search(z["nazev"]))), key=sort_key)


def with_records(text, zaznamy):
    """Text stránky se seznamem zápisů vloženým před „## Prameny“ (jinak na konec)."""
    zs = records(text, zaznamy)
    if not zs:
        return text
    body = "## Zápisy, které dům jmenují\n\nSeznam se doplňuje sám, jak přibývají přečtené zápisy.\n\n| datum | zápis |\n|---|---|\n" + "".join(
        f"| {z.get('datum') or '–'} | [{z['nazev']}](/zdroj/{z['klic']}/) |\n" for z in zs) + "\n"
    i = text.find("\n## Prameny")
    return text[:i + 1] + body + text[i + 1:] if i >= 0 else text.rstrip("\n") + "\n\n" + body


def overview(texts, zaznamy, k_rodum):
    """Podklad rozcestníku /grunty/: {stránka: počet zápisů o domě, první obrázek, rod z web.json (stranky_k_rodum)}."""
    out = {}
    for slug, text in texts.items():
        if MARK.search(text):
            img = re.search(r"""<img[^>]*\ssrc=["']([^"']+)|!\[[^\]]*\]\(([^)\s]+)""", text)
            rod = next((r for r, odkazy in k_rodum.items() if any(u.strip("/") == f"stranka/{slug}" for u, _ in odkazy)), "")
            out[slug] = dict(zapisu=len(records(text, zaznamy)), obrazek=(img[1] or img[2]) if img else "", rod=rod)
    return out


def otisk(slug, text, P, zaznamy, k_osobam):
    osoby = sorted(int(k) for k, odkazy in k_osobam.items() if any(u.strip("/") == f"stranka/{slug}" for u, _ in odkazy))
    data = [[(z["klic"], z.get("datum"), z.get("shrnuti")) for z in records(text, zaznamy)],
            [(k, *(P.get(k, {}).get(x) for x in ("n", "y", "f"))) for k in osoby]]
    return hashlib.sha1(json.dumps(data, ensure_ascii=False).encode()).hexdigest()[:10]


def pages():
    for f in sorted(os.listdir(PAGES)) if os.path.isdir(PAGES) else []:
        if f.endswith(".md"):
            text = open(os.path.join(PAGES, f), encoding="utf-8-sig").read()
            if MARK.search(text):
                yield f[:-3], text


def stale(P, zaznamy, k_osobam):
    return [s for s, t in pages() if MARK.search(t)[3] != otisk(s, t, P, zaznamy, k_osobam)]


def main():
    a = sys.argv[1:]
    if not a or a[0] not in ("stav", "zapisy", "otisk") or (a[0] != "stav" and len(a) < 2):
        sys.exit(__doc__)
    ns = {}
    exec(open(os.path.join(DATA, "osoby.py"), encoding="utf-8").read(), ns)
    zaznamy = json.load(open(os.path.join(DATA, "zaznamy.json"), encoding="utf-8"))
    k_osobam = json.load(open(os.path.join(DATA, "web.json"), encoding="utf-8")).get("stranky_k_osobam", {})
    P, vse = ns["P"], dict(pages())
    if a[0] == "stav":
        old = stale(P, zaznamy, k_osobam)
        for s in old:
            print(f"ZKONTROLOVAT: {s} – data se změnila (nebo chybí otisk)")
        print(f"{len(vse)} stránek domů, {len(old)} ke kontrole")
        return
    want = list(vse) if a[1:] == ["all"] else a[1:]
    chybi = [s for s in want if s not in vse]
    if chybi:
        sys.exit("bez značky <!-- dum: … -->: " + ", ".join(chybi))
    for s in want:
        if a[0] == "zapisy":
            for z in records(vse[s], zaznamy):
                print(" " if f"/zdroj/{z['klic']}" in vse[s] else "*", z.get("datum"), z["klic"])
        else:
            m = MARK.search(vse[s])
            mark = f"<!-- dum: {m[1]} | {m[2]} otisk:{otisk(s, vse[s], P, zaznamy, k_osobam)} -->"
            open(os.path.join(PAGES, s + ".md"), "w", encoding="utf-8").write(vse[s][:m.start()] + mark + vse[s][m.end():])
            print("otisk zapsán:", s)


if __name__ == "__main__":
    main()
