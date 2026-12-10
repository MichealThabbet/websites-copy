#!/usr/bin/env python3
"""Strong batch sweep: BSB München / MDZ for Christian Oriental MSS."""
from __future__ import annotations
import csv, json, re, time
from pathlib import Path
from urllib.parse import quote, urlencode

try:
    from curl_cffi import requests
except ImportError:
    import subprocess, sys
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-q', 'curl_cffi'])
    from curl_cffi import requests

ROOT = Path(__file__).resolve().parents[1] / 'bsb_mdz'
RAW, OUT = ROOT / 'raw', ROOT / 'out'
RAW.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)

# Priority queries: Christian general / Eastern first
QUERIES = [
    # Eastern Christian languages @ BSB shelfmarks / keywords
    ('copt', 'Cod.copt OR Koptisch OR koptische Handschrift OR Coptic manuscript'),
    ('syr', 'Cod.syr OR Syrisch OR syrische Handschrift OR Syriac manuscript OR Garschuni OR Karshuni'),
    ('armen', 'Cod.armen OR Armenisch OR armenische Handschrift'),
    ('aethiop', 'Cod.aethiop OR Äthiopisch OR Geʻez OR Geez OR äthiopische Handschrift'),
    ('christ_arab', 'christlich-arabisch OR christlich arabisch OR Christian Arabic OR arabisch-christlich'),
    ('orient_christ', 'Christlicher Orient OR orientalisch-christlich OR Ostkirche Handschrift'),
]

UA_IMPERSONATE = 'chrome124'

session_hits = []

def get(url, params=None, name='page'):
    for attempt in range(3):
        try:
            r = requests.get(url, params=params, impersonate=UA_IMPERSONATE, timeout=45)
            return r
        except Exception as e:
            time.sleep(1.5 * (attempt + 1))
            last = e
    raise last

def search_mdz(q: str, max_pages: int = 5):
    """MDZ search API-ish / HTML fallback."""
    results = []
    # Primary: digitale-sammlungen search
    for page in range(1, max_pages + 1):
        params = {
            'query': q,
            'page': page,
            'rows': 50,
        }
        # modern search endpoint variants
        urls = [
            f"https://www.digitale-sammlungen.de/de/search?{urlencode({'query': q, 'page': str(page)})}",
            f"https://api.digitale-sammlungen.de/search?{urlencode({'q': q, 'page': page, 'size': 50})}",
        ]
        html = None; used = None; status = None
        for u in urls:
            try:
                r = get(u)
                status = r.status_code
                if r.status_code == 200 and len(r.content) > 500:
                    html = r.text; used = u; break
            except Exception:
                continue
        if not html:
            results.append({'_error': f'no_html page={page} status={status}'})
            break
        fname = RAW / f"mdz_{re.sub(r'[^a-z0-9]+','_', q.lower())[:40]}_p{page}.html"
        fname.write_text(html, encoding='utf-8')
        # extract object links
        # patterns: /de/view/ OR /view/ OR bsb numbers
        links = re.findall(r'href="(https://www\.digitale-sammlungen\.de/[^"]+/view/[^"]+)"', html)
        links += re.findall(r'href="(/de/view/[^"]+)"', html)
        titles = re.findall(r'<h[23][^>]*>(.*?)</h[23]>', html, flags=re.I|re.S)
        bsb_ids = re.findall(r'\b(bsb\d{7,})\b', html, flags=re.I)
        # IIIF / metadata JSON hints
        for i, link in enumerate(dict.fromkeys(links)):
            if link.startswith('/'):
                link = 'https://www.digitale-sammlungen.de' + link
            results.append({
                'source': 'mdz',
                'query': q,
                'page': page,
                'url': link,
                'bsb_id': (bsb_ids[i] if i < len(bsb_ids) else (bsb_ids[0] if bsb_ids else '')),
                'search_url': used,
            })
        for bid in dict.fromkeys(bsb_ids):
            results.append({
                'source': 'mdz_bsb_id',
                'query': q,
                'page': page,
                'url': f'https://www.digitale-sammlungen.de/de/view/{bid}',
                'bsb_id': bid,
                'search_url': used,
            })
        # stop if few new
        if 'keine Treffer' in html.lower() or 'no results' in html.lower():
            break
        if page >= 2 and not links and not bsb_ids:
            break
        time.sleep(0.4)
    return results

def search_bsb_discover(q: str):
    results = []
    # BSB DISCOVER OPAC-ish
    urls = [
        f"https://www.bsb-muenchen.de/suche/?tx_solr%5Bq%5D={quote(q)}",
        f"https://opacplus.bsb-muenchen.de/metaopac/search?View=default&query={quote(q)}",
        f"https://opacplus.bsb-muenchen.de/search?id=opac-de-12&query={quote(q)}",
    ]
    for u in urls:
        try:
            r = get(u)
        except Exception as e:
            results.append({'_error': str(e), 'url': u, 'query': q})
            continue
        name = RAW / f"bsb_{abs(hash(u+q))%10**8}.html"
        name.write_text(r.text, encoding='utf-8')
        if r.status_code != 200:
            results.append({'_error': f'status {r.status_code}', 'url': u, 'query': q})
            continue
        # extract likely manuscript hits
        for m in re.finditer(r'href="(https?://[^"]+)"[^>]*>([^<]{0,200})', r.text):
            href, text = m.group(1), re.sub(r'\s+', ' ', m.group(2)).strip()
            blob = (href + ' ' + text).lower()
            if any(k in blob for k in ['handschrift', 'cod.', 'codex', 'bsb', 'digitale-sammlungen', 'copt', 'syr', 'aethiop', 'armen']):
                if len(text) < 2:
                    continue
                results.append({'source': 'bsb_site', 'query': q, 'url': href, 'title': text[:240], 'search_url': u})
        # shelfmarks
        for sm in re.findall(r'(Cod\.(?:copt|syr|armen|aethiop|arab)\.?\s*\d+)', r.text, flags=re.I):
            results.append({'source': 'bsb_shelfmark', 'query': q, 'shelfmark': sm, 'url': u, 'title': sm})
        time.sleep(0.3)
    return results

def search_bsb_language_pages():
    """Direct language collection pages — high signal."""
    pages = {
        'koptisch': 'https://www.bsb-muenchen.de/sammlungen/orient/sprachen/koptisch/',
        'aethiopisch': 'https://www.bsb-muenchen.de/sammlungen/orient/sprachen/aethiopisch/',
        'orient_overview': 'https://www.bsb-muenchen.de/sammlungen/orient/ueber-die-sammlung/',
        'orientalische_hs': 'https://www.bsb-muenchen.de/sammlungen/handschriften/sprachenregionen/orientalische-handschriften/',
        'syrisch_block': 'https://www.bsb-muenchen.de/sammlungen/handschriften/sprachenregionen/orientalische-handschriften/',
    }
    rows = []
    for key, url in pages.items():
        r = get(url)
        (RAW / f'lang_{key}.html').write_text(r.text, encoding='utf-8')
        text = re.sub(r'<script[\s\S]*?</script>', ' ', r.text, flags=re.I)
        text = re.sub(r'<style[\s\S]*?</style>', ' ', text, flags=re.I)
        plain = re.sub(r'<[^>]+>', '\n', text)
        plain = re.sub(r'\n+', '\n', plain)
        # numbers
        nums = {
            'copt_hs': re.search(r'(\d+)\s*Handschriften', plain),
            'copt_pap': re.search(r'(\d+)\s*Papyri', plain),
        }
        links = re.findall(r'href="(https?://[^"]+digitale-sammlungen[^"]+)"', r.text)
        links += re.findall(r'href="(https?://[^"]+)"', r.text)
        for href in dict.fromkeys(links):
            if any(k in href.lower() for k in ['digitale-sammlungen', 'cod.', 'handschrift', 'copt', 'syr', 'aethiop', 'armen']):
                rows.append({'source': 'bsb_lang_page', 'page_key': key, 'url': href, 'from': url})
        rows.append({'source': 'bsb_lang_meta', 'page_key': key, 'url': url, 'snippet': plain[:1500]})
    return rows

def dedupe(rows):
    seen = set(); out = []
    for r in rows:
        if r.get('_error'):
            out.append(r); continue
        key = (r.get('source'), r.get('url') or '', r.get('shelfmark') or '', r.get('bsb_id') or '', r.get('title') or '')
        if key in seen: continue
        seen.add(key); out.append(r)
    return out

def main():
    all_rows = []
    print('== language pages ==')
    all_rows.extend(search_bsb_language_pages())
    for tag, q in QUERIES:
        print('== query', tag, '==')
        all_rows.extend(search_mdz(q, max_pages=3))
        all_rows.extend(search_bsb_discover(q))
    all_rows = dedupe(all_rows)

    # split clean hits
    hits = [r for r in all_rows if not r.get('_error') and (r.get('url') or r.get('shelfmark'))]
    errors = [r for r in all_rows if r.get('_error')]

    (OUT / 'BSB_MDZ_HITS.json').write_text(json.dumps({'count': len(hits), 'errors': len(errors), 'hits': hits, 'errors_detail': errors[:50]}, ensure_ascii=False, indent=2), encoding='utf-8')

    fields = ['source', 'query', 'page_key', 'shelfmark', 'bsb_id', 'title', 'url', 'from', 'search_url', 'page']
    with (OUT / 'BSB_MDZ_HITS.csv').open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        w.writeheader()
        for r in hits:
            w.writerow(r)

    # Christian oriental focused filter
    keys = ('copt', 'kopt', 'syr', 'armen', 'aethiop', 'äthiop', 'geez', "ge'ez", 'garsch', 'karsh', 'christ', 'orient')
    focused = []
    for r in hits:
        blob = ' '.join(str(r.get(k, '')) for k in r).lower()
        if any(k in blob for k in keys):
            focused.append(r)
    focused = dedupe(focused)
    with (OUT / 'BSB_MDZ_CHRISTIAN_ORIENTAL.csv').open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        w.writeheader()
        for r in focused:
            w.writerow(r)

    summary = {
        'hits_total': len(hits),
        'christian_oriental_focused': len(focused),
        'errors': len(errors),
        'files': {
            'csv_all': 'bayern/bsb_mdz/out/BSB_MDZ_HITS.csv',
            'csv_focus': 'bayern/bsb_mdz/out/BSB_MDZ_CHRISTIAN_ORIENTAL.csv',
            'json': 'bayern/bsb_mdz/out/BSB_MDZ_HITS.json',
        }
    }
    (OUT / 'SUMMARY.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
