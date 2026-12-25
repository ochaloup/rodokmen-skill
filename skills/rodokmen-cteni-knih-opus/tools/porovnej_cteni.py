#!/usr/bin/env python3
"""Rozdíly dvou nezávislých čtení úseku: porovnej_cteni.py <první.tsv> <druhé.tsv>

Vypíše datum, obec, osoby a slova doslovného textu (pravopis zjednodušený); za |T| jsou slova textu. Sloupec ostatni
neporovnává, ten projde rozhodčí sám.
"""
import sys,re,unicodedata
from difflib import SequenceMatcher as M
u=lambda s:''.join(c for c in unicodedata.normalize('NFD',s.lower().replace('æ','ae').replace('œ','oe').replace('ß','ss').replace('ÿ','y')) if not unicodedata.combining(c))
rd=lambda f:[(l.rstrip('\n').split('\t')+['']*10)[:10] for l in open(f,encoding='utf-8') if l.strip()][1:]
def w(s):
    s=re.sub(r'\([a-z]{1,5}\)','',s)
    s=re.sub(r'(\w)[=„,\-]* ?/ ?(?=[a-z])',r'\1',s)
    s=re.sub(r'\[(?:poznámka|škrt|nad)[^\]]*\]|\[[^\]]*\]',' ',s)
    r=[]
    for t in re.findall(r'[a-z0-9]+',u(s)):
        for a,b in (('rz','r'),('cz','c'),('tz','c'),('ts','c'),('ss','s'),('ch','h'),('z','s'),('w','v'),('y','i'),('j','i'),('g','i'),('ie','e'),('ck','k'),('th','t'),('ll','l'),('nn','n'),('tt','t'),('ff','f'),('ii','i')): t=t.replace(a,b)
        r.append(t)
    return r
def os_(s):
    s=u(s.replace(' [?]',''))
    return dict(x.split(': ',1) for x in s.split('; ') if ': ' in x)
def par(fa, fb):
    A,B=rd(fa),rd(fb); use=set(); out=[]
    WB=[' '.join(w(b[9])) for b in B]
    for a in A:
        wa=' '.join(w(a[9])); c=[]
        for i,b in enumerate(B):
            if i in use or abs(int(b[0].rstrip('LR'))-int(a[0].rstrip('LR')))>1: continue
            c.append((M(None,wa,WB[i],autojunk=False).ratio()+.4*(b[1]==a[1])+.2*(b[0]==a[0]),i))
        s,i=max(c) if c else (0,None)
        if s<.8: out.append((a,None)); continue
        use.add(i); out.append((a,B[i]))
    return out,[b for i,b in enumerate(B) if i not in use]
def slova(a,b):
    x,y=w(a[9]),w(b[9]); r=[]
    for op,i1,i2,j1,j2 in M(None,x,y,autojunk=False).get_opcodes():
        p,q=''.join(x[i1:i2]),''.join(y[j1:j2])
        if op=='equal' or p==q: continue
        if len(p)>3 and len(q)>3 and M(None,p,q).ratio()>.86: continue
        r.append(f'{" ".join(x[i1:i2])}×{" ".join(y[j1:j2])}')
    return r
if __name__=='__main__':
    P,Z=par(*(sys.argv[1:3] if len(sys.argv)==3 else sys.exit(__doc__))); no=nt=0
    for a,b in P:
        if b is None: print('CHYBÍ V DRUHÉM',a[:5]); continue
        d=[]
        if a[0]!=b[0]: d.append(f'strana {a[0]}×{b[0]}')
        if a[1]!=b[1]: d.append(f'DATUM {a[1]}×{b[1]}')
        if a[3]!=b[3]: d.append(f'OBEC {a[3]}×{b[3]}')
        p,q=os_(a[4]),os_(b[4])
        for k in sorted(set(p)|set(q)):
            if p.get(k)!=q.get(k): d.append(f'{k}: {p.get(k)}×{q.get(k)}')
        no+=bool(d); t=slova(a,b); nt+=bool(t)
        if d or t: print(a[0],a[1],a[4][:60],'|',' ; '.join(d),'|T|',' ; '.join(t))
    for b in Z: print('CHYBÍ V PRVNÍM',b[:5])
    print(len(P),'v údajích',no,'v textu',nt)
