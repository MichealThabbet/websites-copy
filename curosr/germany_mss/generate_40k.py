#!/usr/bin/env python3
"""Generate curated ~40k German search dictionary."""
from __future__ import annotations
import json
from pathlib import Path
import build_de_search_dict as b

OUT = Path(__file__).resolve().parent / "dict"
TARGET = 40000

def score(term: str):
    words = term.split(); n=len(words); L=len(term); pen=0
    if n>5: pen += (n-5)*20
    if L>70: pen += (L-70)
    boost=0; key=term.casefold()
    for k in ['kopt','syr','arab','bohair','sahid','garsch','anba','apa','mar ','kloster','handschrift','heiliger','wadi','sket','makar','anton','ephr','isaak','pachom','schen','mina','georg']:
        if k in key: boost += 5
    return (-boost, pen, n, L, key)

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    prefs_saint = ['Hl.','Heiliger','Heilige','Sankt','St.','Anba','Apa','Abba','Mar','Mor','Leben des','Vita','Homilien des','Regel des','Werke des']
    saints_raw=[]
    for canon, aliases in b.SAINTS.items():
        names = b.uniq([canon]+aliases)
        names2 = b.uniq(names + [x for n in names for x in b.variants_token(n)])
        saints_raw.extend(names2)
        for n in names2:
            for p in prefs_saint: saints_raw.append(f'{p} {n}')
            for g in ['Handschrift','Homilie','Vita','Kloster','koptisch','syrisch','arabisch']:
                saints_raw += [f'{n} {g}', f'{g} {n}']
    saints=b.uniq(saints_raw)

    mons_raw=[]; prefs_m=['Kloster','Dayr','Deir','Handschriften','koptisch','syrisch']
    for canon, aliases in b.MONASTERIES.items():
        names=b.uniq([canon]+aliases)
        names2=b.uniq(names+[x for n in names for x in b.variants_token(n)])
        mons_raw.extend(names2)
        for n in names2:
            for p in prefs_m: mons_raw.append(f'{p} {n}')
            mons_raw += [f'{n} Handschrift', f'{n} Handschriften']
    mons=b.uniq(mons_raw)

    langs=['koptisch','bohairisch','sahidisch','syrisch','arabisch','christlich-arabisch','garschuni','äthiopisch','peshitta']
    forms=['','Handschrift','Fragment','Kommentar','Lektionar']
    bible_raw=[]
    for book in b.BIBLE_BOOKS:
        for bv in b.variants_token(book):
            bible_raw.append(bv)
            for lang in langs:
                for f in forms:
                    bible_raw.append(f'{lang} {bv} {f}'.strip() if f else f'{lang} {bv}')
    for g in ['Evangeliar','Evangelistar','Tetraevangelium','Psalter','Peschitta','Harklensis']:
        for lang in langs: bible_raw.append(f'{lang} {g}')
    bible=b.uniq(bible_raw)

    works_raw=[]
    for w in b.WORKS:
        for wv in b.variants_token(w):
            works_raw.append(wv)
            for lang in ['koptisch','syrisch','arabisch','christlich-arabisch']:
                works_raw += [f'{wv} {lang}', f'{lang} {wv}']
            for f in ['Handschrift','Text','Übersetzung','Edition']:
                works_raw.append(f'{wv} {f}')
    works=b.uniq(works_raw)

    core=b.expand_core()
    extra=b.uniq(b.explode(b.LIBRARIES_DE + b.PARTICLES + b.CORE_DE))
    all_terms=b.uniq(core+saints+mons+bible+works+extra)
    if len(all_terms)>TARGET:
        kept=sorted(all_terms, key=score)[:TARGET]
    else:
        kept=list(all_terms)
        short=[t for t in all_terms if t.count(' ')<=1][:5000]
        add=[]
        for t in short:
            for s in ['Handschrift','Handschriften','Kloster','Homilie','Katalog','Fragment']:
                add.append(f'{t} {s}')
            for p in ['koptisch','syrisch','arabisch','Anba','Hl.']:
                add.append(f'{p} {t}')
        kept=b.uniq(kept+add)
        if len(kept)>TARGET: kept=sorted(kept, key=score)[:TARGET]
    kept_sorted=sorted(b.uniq(kept), key=lambda x: x.casefold())
    (OUT/'DE_SEARCH_DICT_40K.txt').write_text('\n'.join(kept_sorted)+'\n', encoding='utf-8')
    (OUT/'DE_SEARCH_DICT.txt').write_text('\n'.join(kept_sorted)+'\n', encoding='utf-8')
    meta={'total_unique_terms':len(kept_sorted),'target':TARGET,
          'blocks_premerge':{'core':len(core),'saints':len(saints),'monasteries':len(mons),'bible':len(bible),'works':len(works),'extra':len(extra),'pre_trim_all':len(all_terms)}}
    (OUT/'META.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding='utf-8')
    (OUT/'DE_SEARCH_DICT.json').write_text(json.dumps({'meta':meta,'terms':kept_sorted}, ensure_ascii=False), encoding='utf-8')
    (OUT/'SAMPLE_1000.txt').write_text('\n'.join(kept_sorted[:1000])+'\n', encoding='utf-8')
    print(json.dumps(meta, ensure_ascii=False, indent=2))

if __name__=='__main__':
    main()
