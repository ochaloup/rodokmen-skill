"""Data pro záložku Strom a pohled „V čase“: příbuzní, životy a události z data/osoby.py.

Modul bez vlastního spouštění. Používá ho tools/export_web.py (web) a tools/kontrola.py (rozpory v letech příbuzných).
"""
import re

ROZPTYL = 10   # o kolik let může být vedle údaj „asi“

SIDE_VZTAH = ("sourozenec", "dite", "manzel", "pribuzny")


def tree_data(P, SIDE, slugs, people, recs, slugify):
    """Data pro záložku Strom: osoby (předci + SIDE s polem `vztah`) a vazby. Každá osoba má `p` (rodiče) a `sp`
    (manželé); děti a sourozence si stránka dopočítá. Sourozenec předka, jehož rodiče neznáme, nese `sib` = předek.
    Nevlastní příbuzný (`polo`) dostane jen společného rodiče: u sourozence "otec"/"matka", u dítěte předka k."""
    nodes, side_of = {}, {}
    for k in sorted(P):
        s = slugs.get(k)
        if not s or s not in people or people[s]["k"] != k:
            continue
        p = people[s]
        nodes[s] = dict(id=s, n=p["name"], y=p["y"], st=p["st"], sex=p["sex"], k=k, rel=p["rel"], line=p["lineSlug"],
                        f=p["facts"][:8], note=p["note"][:320] + ("…" if len(p["note"]) > 320 else ""),
                        nr=len(p["records"]), p=[x for x in (p["father"], p["mother"]) if x],
                        sp=[x for x in [p["spouse"]] if x and k > 1])
    used = set(nodes)
    for i, s in enumerate(SIDE):
        v, anc = s.get("vztah"), slugs.get(s.get("k"))
        if v not in SIDE_VZTAH or anc not in nodes:
            continue
        full = s["n"].strip()
        short = re.sub(r"\s*\([^()]*\)$", "", full).strip() or full   # „Marie Nováková (sestra Jana)“ → jméno
        sid = slugify(short) or f"osoba-{i}"
        while sid in used:
            sid += "-" + str(i)
        used.add(sid)
        st = s.get("st") or ("doc" if s.get("r") else "fam")
        sex = s.get("sex") or ("F" if re.search(r"ová\b", short) else "M")
        node = dict(id=sid, n=short, nf=full if full != short else None, y=s.get("y", ""), st=st, sex=sex, vztah=v,
                    of=anc, t=s.get("t", ""), partner=s.get("partner"), p=[], sp=[],
                    r=[dict(key=r, title=recs[r]["title"]) for r in s.get("r", []) if r in recs])
        a = nodes[anc]
        polo = s.get("polo")
        if polo:
            node["polo"] = 1
        if v == "sourozenec":
            node["p"] = list(a["p"])
            if polo:   # bez určeného rodiče (polo=True) se do stromu napojí jen k sourozenci
                k2 = {"otec": 2 * a["k"], "matka": 2 * a["k"] + 1}.get(polo)
                node["p"] = [slugs[k2]] if slugs.get(k2) in nodes else []
            if not node["p"]:
                node["sib"] = anc
        elif v == "dite":
            node["p"] = [anc] + ([] if polo else [x for x in a["sp"] if nodes.get(x, {}).get("k")][:1])
        elif v == "manzel":
            node["sp"] = [anc]
            a["sp"].append(sid)
        side_of.setdefault(anc, []).append(sid)
        nodes[sid] = node
    for n in nodes.values():   # prázdná pole pryč – menší soubor
        for key in [k for k, x in n.items() if x in (None, "", [])]:
            del n[key]
    return dict(root=slugs.get(1), nodes=list(nodes.values()))


# --- Časová osa (pohled „V čase“ na záložce Strom): události osob s datem a mírou přesnosti -----------------------
# Data se jen čtou. Datum = dict(y, m?, d?, q?): q = "asi" | "před" | "po" | "snad" (snad = nejisté čtení „(?)“).
_DATE_FULL = re.compile(r"(\d{1,2})\.\s*(\d{1,2})\.\s*(\d{4})")
_DATE_MY = re.compile(r"\b(\d{1,2})/(\d{4})\b")
_DATE_Y = re.compile(r"(?<![\d/.])(1[5-9]\d\d|20[0-4]\d)(?!\d)")
_QUAL = (("před", "před"), ("nejpozději", "před"), ("po", "po"), ("nejdříve", "po"), ("asi", "asi"), ("kolem", "asi"),
         ("cca", "asi"), ("mezi", "mezi"), ("≈", "asi"), ("snad", "snad"), ("pravděpodobně", "snad"))
_MONTHS = {"led": 1, "únor": 2, "břez": 3, "dub": 4, "květ": 5, "června": 6, "červen": 6, "července": 7, "červenec": 7,
           "srp": 8, "září": 9, "říj": 10, "listop": 11, "prosin": 12}


def parse_date(text):
    """První datum v textu → dict(y, m, d, q, at) nebo None (at = pozice v textu). Kvalifikátor hledá těsně před datem."""
    best = None
    for rx, kind in ((_DATE_FULL, "dmy"), (_DATE_MY, "my"), (_DATE_Y, "y")):
        for m in rx.finditer(text):
            if kind == "my" and not 1 <= int(m.group(1)) <= 12:   # „22/1492“ je číslo domu, ne měsíc/rok
                continue
            if kind != "dmy" and re.search(r"(č\.|čp\.|č\. p\.|No\.?)\s*(\d+/)?$", text[:m.start()]):   # „čp. 1050“
                continue
            if best is None or m.start() < best[0].start():
                best = (m, kind)
            break
    if not best:
        return None
    m, kind = best
    if kind == "dmy":
        d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        out = dict(y=y, m=mo, d=d) if 1 <= mo <= 12 and 1 <= d <= 31 else dict(y=y)
    elif kind == "my":
        out = dict(y=int(m.group(2)), m=int(m.group(1))) if 1 <= int(m.group(1)) <= 12 else dict(y=int(m.group(2)))
    else:
        out = dict(y=int(m.group(1)))
        before = text[max(0, m.start() - 22):m.start()].lower()
        mon = next((v for k, v in _MONTHS.items() if re.search(r"\b" + k + r"\w*\s*$", before)), None)
        if mon:   # „v březnu 1809“
            out["m"] = mon
    before = text[max(0, m.start() - 16):m.start()].lower()
    for word, q in _QUAL:
        if re.search(r"(^|[\s(])" + re.escape(word) + r"\b[^\d]*$", before) or (word == "≈" and before.rstrip().endswith("≈")):
            out["q"] = q
            break
    after = text[m.end():m.end() + 20]
    rng = re.match(r"\s*(?:[–-]|a\b)\s*(?:asi\s+)?(?:\d{1,2}/)?(1[5-9]\d\d|20[0-4]\d)\b", after)
    if rng and not rng.group(0).lstrip().startswith(("–", "-")) and out.get("q") != "mezi":
        rng = None   # „… 1773 a 1780“ jen po „mezi“
    if rng and int(rng.group(1)) > out["y"]:   # „† 1781–1783“, „asi 1730–1739“
        out["y2"] = int(rng.group(1))
        out.setdefault("q", "mezi")
    if "q" not in out and re.match(r"\s*\(\?\)", after):
        out["q"] = "snad"
    out["at"] = m.start()
    return out


def _clean(dt):
    return {k: v for k, v in dt.items() if k != "at"} if dt else None


_ZIL = re.compile(r"(?:nejspíš\s+|snad\s+)?(?:doložen|zmíněn|zmiňován|uváděn|žil|žije)\w*\b", re.I)


def parse_years(y):
    """Pole `y` → (narození, úmrtí, žil) jako data nebo None. „doložena 1713–1728“ jsou roky, kdy žila, ne narození
    a úmrtí; „– po 1921“ také znamená jen, že tehdy ještě žil. `žil` má u rozmezí i y2."""
    casti = [c for c in re.split(r",\s*|\s*[–—]\s*(?=†)", (y or "").strip()) if re.search(r"\d{4}", c)]
    b = d = alive = None
    for c in casti:
        c = c.strip()
        zil = _ZIL.match(c)
        if zil:
            roky = [int(x) for x in re.findall(r"(?<!\d)\d{4}", c)]
            alive = dict(y=min(roky), **(dict(y2=max(roky)) if max(roky) > min(roky) else {}))
            continue
        if re.match(r"(nejspíš\s+|snad\s+)?†", c):
            d = _clean(parse_date(c))
            continue
        head, pomlcka, tail = re.sub(r"(?<=\d{4})\s*-\s*(?=\d{4})", "–", c).partition("–")
        if c.startswith("*") and "†" not in tail and re.match(r"\s*\d{4}\b", tail):   # „* asi 1652–1657“ = rozmezí narození
            b = _clean(parse_date(c))
            continue
        if _ZIL.match(tail.strip()):
            alive = dict(y=int(re.findall(r"\d{4}", tail)[-1]))
            tail = ""
        if re.match(r"po\b", c):   # „po 1921“ bez pomlčky
            head, tail = "", c
        b = (_clean(parse_date(head)) if re.search(r"\d{4}", head) and not head.strip().startswith("?") else None) or b
        d = (_clean(parse_date(tail)) if re.search(r"\d{4}", tail) else None) or d
    if d and d.get("q") == "po":
        alive, d = alive or d, None
    return b, d, alive


_EV_SYM = (("*", "b"), ("†", "d"))


def fact_event(f):
    """Jeden fakt z `f` → (druh, datum) nebo None. Druhy: b narození/křest, m sňatek, d úmrtí, f jiný fakt s rokem."""
    s = f.strip()
    lead = re.match(r"^(\d\.\s*)?(×|\*|†)\s*(I{1,3}\b|\d\.)?", s)
    if lead:
        sym = lead.group(2)
        kind = {"*": "b", "×": "m", "†": "d"}[sym]
        rest = s[lead.end():]
        if kind == "b" and ";" in rest:   # „* asi 1755 …; pravděpodobně * a pokř. 21. 4. 1756“ – první část
            rest = rest.split(";")[0]
        dt = parse_date(rest)
        return (kind, dt) if dt and dt["at"] < 40 else (kind, None)
    if re.match(r"^(pokřt|křest (?!dcer|syn|dět|dít|vnu|sest|brat))", s):
        dt = parse_date(s)
        return ("b", dt) if dt else None
    if re.search(r"[*†×]", s):   # fakt o někom jiném („1. manžel … († před 1864)“) – rok nepatří této osobě
        return None
    dt = parse_date(s)
    if not dt:
        return None
    if dt.get("q") == "mezi":   # „rychtář (1790–1799)“ = doloženo v rozmezí, ne nejisté datum
        del dt["q"]
    return ("f", dt)


def _place(text, places_rx):
    for name, rx in places_rx:
        if rx.search(text):
            return name
    return None


def _ord(dt):
    return dt["y"] * 10000 + dt.get("m", 0) * 100 + dt.get("d", 0) if dt else None


def sedi(fakt, rok):
    """Může fakt s datem popisovat totéž co rok v poli y? „před 1921“ sedí s úmrtím 1901, „asi 1740“ s 1738."""
    a, b = fakt["y"], rok["y"]
    if "před" in (fakt.get("q"), rok.get("q")):
        return a >= b if rok.get("q") != "před" else a <= b or fakt.get("q") == "před"
    if "po" in (fakt.get("q"), rok.get("q")):
        return a <= b if rok.get("q") != "po" else a >= b
    return abs(a - b) <= (ROZPTYL if fakt.get("q") or rok.get("q") else 1) or b <= a <= rok.get("y2", b)


def timeline_data(tree, people, recs, places_rx):
    """Data pro pohled „V čase“ (web/src/generated/cas.json), klíčované stejnými id jako strom.json.
    Vrací (data, nečitelné, podezřelé) – nečitelné a podezřelé export jen vypíše, data nemění."""
    out, unread, odd = {}, [], []
    rec_date = {k: _clean(parse_date(r["date"] or "")) for k, r in recs.items()}
    byid = {n["id"]: n for n in tree["nodes"]}
    for n in tree["nodes"]:
        sid = n["id"]
        p = people.get(sid) if n.get("k") else None
        facts = list(p["facts"]) if p else []
        text = n.get("t", "")
        evs = []
        for f in facts:
            r = fact_event(f)
            if r is None:
                continue
            kind, dt = r
            if dt is None:
                if kind in "bd" and re.search(r"\d{4}", f[:40]):
                    unread.append((sid, f"datum ve faktu „{f[:80]}“ nejde přečíst"))
                continue
            ev = dict(k=kind, t=f, **_clean(dt))
            pl = _place(f, places_rx)
            if pl:
                ev["pl"] = pl
            evs.append(ev)
        yb, yd, alive = parse_years(n.get("y", ""))
        if text:   # příbuzní ze SIDE: narození, křest a úmrtí z textu (pole y má přednost – text zmiňuje i jiné lidi)
            for kind, rx in (("b", r"(?:\*|pokřt\w*|narozen\w*)\s*(?:a pokř\.\s*)?"), ("d", r"(?:†|zemřel\w*)\s*")):
                for m in re.finditer(rx, text):
                    dt = parse_date(text[m.end():m.end() + 30])
                    ref = yb if kind == "b" else yd
                    if dt and dt["at"] < 8 and ref and ref["y"] == dt["y"]:   # jen upřesní den; jiný rok patří někomu z textu
                        snip = re.split(r"[,;()]", text[m.end() + dt["at"]:m.end() + 40])[0]
                        evs.append(dict(k=kind, t=(text[m.start():m.end() + dt["at"]] + snip).strip(" ,;:"), **_clean(dt)))
                        break
            for m in re.finditer(r"\b(?:vdala|vdávala|oženil|ženil|sňatek|svatb\w*)\b", text):   # „8. 6. 1920 se … vdala“
                win0 = max(0, m.start() - 40)
                cands = [(abs(x.start() + win0 - m.start()), x) for x in _DATE_FULL.finditer(text[win0:m.end() + 40])]
                cands += [(abs(x.start() + win0 - m.start()) + 5, x) for x in _DATE_Y.finditer(text[m.start():m.end() + 25])]
                if cands:
                    x = min(cands, key=lambda c: c[0])[1]
                    dt = parse_date(x.group(0))
                    evs.append(dict(k="m", t=text[max(0, m.start() - 20):m.end() + 30].strip(" ,;"), **_clean(dt)))
                    break
        rkeys = (p["records"] if p else [x["key"] for x in n.get("r", [])])
        for key in rkeys:
            dt = rec_date.get(key)
            r = recs.get(key)
            if not r:
                continue
            if not dt:
                if r["date"] and not re.search(r"stol", r["date"]):
                    unread.append((sid, f"datum zápisu {key} („{r['date']}“) nejde přečíst"))
                continue
            same = next((e for e in evs if e["k"] in "bmd" and e["y"] == dt["y"] and e.get("m") == dt.get("m")
                         and e.get("d") == dt.get("d") and {"N": "b", "O": "m", "Z": "d"}.get(r["kind"]) == e["k"]), None)
            if same:   # zápis dokládá událost, kterou už máme z faktů – jen připojit odkaz
                same["r"] = key
                continue
            evs.append(dict(k="r", rk=r["kind"], t=r["title"], r=key, **dt))
        # roky v poli y mají přednost; fakt je jen zpřesní na den
        for kind, ye, what in (("b", yb, "narození"), ("d", yd, "úmrtí")):
            fakta = [e for e in evs if e["k"] == kind and (e["t"].lstrip()[:1] in "*†" or not p or ye)]
            shodna = [e for e in fakta if not ye or sedi(e, ye)]
            if p and ye and not shodna and any(e["t"].lstrip()[:1] in "*†" for e in fakta):
                odd.append((sid, f"{what} v poli y ({n['y']}) a ve faktech ({fakta[0]['y']}) nesouhlasí"))
            shodna.sort(key=lambda e: e.get("q") in ("před", "po"))   # „† před 1768“ až za přesným dnem
            for e in evs:
                if e["k"] == kind and e is not (shodna or [None])[0]:
                    e["k"] = "f"
        b = next((e for e in evs if e["k"] == "b"), None)
        d = next((e for e in evs if e["k"] == "d"), None)
        if not b and yb:
            b = dict(k="b", t=n.get("y", ""), **yb)
            if text or not p:   # příbuzný: narození jen z pole y
                evs.append(b)
        if not d and yd:
            d = dict(k="d", t=n.get("y", ""), **yd)
        if alive:
            evs.append(dict(k="f", t=n.get("y", ""), **alive))
        evs.sort(key=lambda e: (_ord(e), "bmrfd".index(e["k"])))
        dated = [e for e in evs if e.get("y")]
        if not dated and not b and not d:
            continue
        if d and d.get("q") != "před":   # zápisy po smrti (sňatek dítěte, „syn zemřelého …“) jen označit, rozpětí neprodlužují
            for e in dated:
                if e["k"] in "rf" and e["y"] > d["y"]:
                    e["pm"] = 1
        if b and b.get("q") not in ("před", "po"):   # zápisy o rodině z doby před narozením (sňatek rodičů, křest sourozence)
            for e in dated:
                if e["k"] in "rf" and e["y"] < b["y"]:
                    e["pre"] = 1
            if b.get("q") not in ("asi", "snad"):
                early = [e for e in dated if e["k"] == "m" and e["y"] < b["y"]]
                if early and not p:   # předky hlídá chronologie.py
                    early[0]["k"] = "f"
                    early[0]["pre"] = 1
        own = [e for e in dated if not e.get("pm") and not e.get("pre")]
        if alive and not b:   # fakta mluví i o domu a příbuzných; doložené roky určuje pole y, svatba a vlastní zápisy
            own = [e for e in own if e["k"] != "f" or e["t"] == n.get("y", "")]
        ys = [e["y"] for e in own] + [e["y2"] for e in own if e.get("y2")]
        item = dict(ev=evs)
        if b:
            item["b"] = {k: v for k, v in b.items() if k in ("y", "m", "d", "q", "y2")}
        if d:
            item["d"] = {k: v for k, v in d.items() if k in ("y", "m", "d", "q", "y2")}
        if ys:
            item["att"] = [min(ys), max(ys)]
        live = "Žijící" in (p["note"] if p else text) and not d
        if live:
            item["live"] = 1
        out[sid] = item
        if not p and b and d and not {b.get("q"), d.get("q")} & {"před", "po"} and d.get("y2", d["y"]) < b["y"]:
            odd.append((sid, f"úmrtí {d['y']} je před narozením {b['y']}"))
    # boční příbuzní proti rodičům (dvojice předků hlídá chronologie.py)
    for sid, item in out.items():
        cb = item.get("b")
        if not cb or byid[sid].get("k") or cb.get("q") in ("před", "po"):
            continue
        for par in byid[sid].get("p", []):
            pb, pd = out.get(par, {}).get("b"), out.get(par, {}).get("d")
            zena = byid[par].get("sex") == "F"
            if pb and pb.get("q") not in ("před", "po"):
                vule = ROZPTYL if pb.get("q") or cb.get("q") else 0
                vek = cb["y"] - pb["y"]
                if vek + vule < 15 or vek - vule > (50 if zena else 75):
                    odd.append((sid, f"rodič {byid[par]['n']} ({byid[par].get('y', '')}) by měl při narození {cb['y']} {vek} let"))
            if pd and pd.get("q") not in ("po",) and pd.get("y2", pd["y"]) + (ROZPTYL if pd.get("q") == "asi" else 0) < cb["y"] - (0 if zena else 1):
                odd.append((sid, f"narození {cb['y']} je až po úmrtí rodiče {byid[par]['n']} ({byid[par].get('y', '')})"))
    return out, unread, odd


def hlaseni(tree, odd, unread, SIDE, P):
    """Věty pro kontrola.py. Prověřený případ se odškrtne u osoby: overeno={"cas": "proč údaj platí"}."""
    byid = {n["id"]: n for n in tree["nodes"]}

    def zdroj(n):
        return P[n["k"]] if n.get("k") else next((s for s in SIDE if s.get("k") == byid[n["of"]]["k"] and s["n"].strip() == n.get("nf", n["n"])), {})
    return [f"{'osoba ' + str(n['k']) if n.get('k') else 'boční příbuzný k č. ' + str(byid[n['of']]['k'])} ({n['n']}): {text}"
            for sid, text in odd + unread for n in [byid[sid]] if "cas" not in (zdroj(n).get("overeno") or {})]



def kontrola(P, SIDE, SAME, zaznamy):
    """Totéž, co uvidí web, nad surovými daty. Vrací věty o rozporech."""
    def je(k):
        k = SAME.get(k, k)
        return str(k) if k in P else None
    slugs = {k: str(k) for k in P if isinstance(k, int) and k not in SAME}
    people = {str(k): dict(k=k, name=P[k].get("n", ""), y=P[k].get("y", ""), st=P[k].get("st", ""), rel="", lineSlug="",
                           sex=P[k].get("sex", "M") if k == 1 else "F" if k % 2 else "M", note=P[k].get("note") or "",
                           facts=[f for f in P[k].get("f", []) if isinstance(f, str)], records=P[k].get("r", []),
                           father=je(2 * k), mother=je(2 * k + 1), spouse=je(k ^ 1) if k > 1 else None) for k in slugs}
    recs = {z["klic"]: dict(title=z.get("nazev", ""), date=z.get("datum") or "", kind=z.get("druh", "J")) for z in zaznamy}
    tree = tree_data(P, SIDE, slugs, people, recs, lambda t: re.sub(r"\W+", "-", t.lower()))
    _, unread, odd = timeline_data(tree, people, recs, [])
    return hlaseni(tree, odd, unread, SIDE, P)


def kontrola_historie(hist, mista):
    """Chyby v data/historie.json (dějinné události pro pohled „V čase“); soubor je nepovinný."""
    err, ids = [], set()
    for i, e in enumerate(hist.get("udalosti", []) if isinstance(hist, dict) else []):
        nm = f"historie.json: událost {e.get('id') or i + 1}"
        if not e.get("id") or e["id"] in ids:
            err.append(f"{nm}: chybí nebo se opakuje id")
        ids.add(e.get("id"))
        if not isinstance(e.get("od"), int) or (e.get("do") is not None and (not isinstance(e["do"], int) or e["do"] < e["od"])):
            err.append(f"{nm}: od/do musí být roky (čísla) a do ≥ od")
        if not (e.get("nazev") or "").strip() or not (e.get("zdroj") or "").strip():
            err.append(f"{nm}: chybí název nebo zdroj")
        if e.get("druh") not in ("valka", "epidemie", "hlad", "reforma", "stat", "povstani"):
            err.append(f"{nm}: neznámý druh '{e.get('druh')}' (valka / epidemie / hlad / reforma / stat / povstani)")
        if e.get("oblast") not in ("cz", "cechy", "morava", "sk", "cs"):
            err.append(f"{nm}: neznámá oblast '{e.get('oblast')}' (cz / cechy / morava / sk / cs)")
        err += [f"{nm}: obec '{x}' není v mista.json" for x in e.get("mista", []) if x not in mista]
    return err
