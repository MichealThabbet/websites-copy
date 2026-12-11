#!/usr/bin/env python3
"""Strong credit-efficient sweep for BSB München Christian Oriental MSS.

MDZ web UI is behind Anubis bot-wall from datacenter IPs, so this script uses:
- Deutsche Digitale Bibliothek API
- Europeana API (demo key)
- BSB static Orient language pages
- IIIF manifest endpoint when bsb IDs appear
"""
from __future__ import annotations

import csv
import json
import re
import time
from pathlib import Path
from urllib.parse import quote

try:
    from curl_cffi import requests
except ImportError:
    import subprocess, sys

    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "curl_cffi"])
    from curl_cffi import requests

ROOT = Path(__file__).resolve().parents[1] / "bsb_mdz"
RAW, OUT = ROOT / "raw", ROOT / "out"
RAW.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)


def get(url: str, **kw):
    return requests.get(url, impersonate="chrome124", timeout=45, **kw)


def dedupe(rows):
    seen = set()
    out = []
    for r in rows:
        key = (
            r.get("source"),
            r.get("id") or "",
            r.get("url") or "",
            r.get("title") or "",
            r.get("query") or "",
        )
        if key in seen:
            continue
        seen.add(key)
        out.append(r)
    return out


def ddb_search(queries):
    hits = []
    for q in queries:
        urls = [
            f"https://api.deutsche-digitale-bibliothek.de/search?query={quote(q)}&rows=100",
            f"https://api.deutsche-digitale-bibliothek.de/search?query={quote(q + ' Bayerische Staatsbibliothek')}&rows=100",
        ]
        for uu in urls:
            try:
                r = get(uu, headers={"Accept": "application/json"})
            except Exception as e:
                hits.append({"source": "ddb", "query": q, "error": str(e), "url": uu})
                continue
            (RAW / f"ddb_{abs(hash(uu)) % 10**8}.json").write_bytes(r.content)
            if r.status_code != 200:
                hits.append({"source": "ddb", "query": q, "error": f"status {r.status_code}", "url": uu})
                continue
            try:
                data = r.json()
            except Exception:
                continue
            docs = ((data.get("results") or {}).get("docs") or data.get("docs") or [])
            if not docs and isinstance(data.get("results"), list):
                docs = data["results"]
            if not isinstance(docs, list):
                continue
            for d in docs:
                title = d.get("title") or d.get("label") or ""
                if isinstance(title, list):
                    title = " | ".join(map(str, title))
                provider = d.get("provider") or d.get("provider_fct") or d.get("institution") or ""
                if isinstance(provider, list):
                    provider = " | ".join(map(str, provider))
                item_id = str(d.get("id") or d.get("itemId") or "")
                url = ""
                if isinstance(d.get("preview"), dict):
                    url = d["preview"].get("href") or ""
                url = url or d.get("url") or (f"https://www.deutsche-digitale-bibliothek.de/item/{item_id}" if item_id else "")
                blob = f"{title} {provider} {json.dumps(d, ensure_ascii=False)[:500]}".lower()
                # keep BSB / Bavaria / oriental christian signals
                keep = any(
                    k in blob
                    for k in [
                        "bayerische staatsbibliothek",
                        "bsb",
                        "münchen",
                        "munchen",
                        "cod.copt",
                        "cod.syr",
                        "cod.armen",
                        "cod.aethiop",
                        "kopt",
                        "syrisch",
                        "armen",
                        "äthiop",
                        "aethiop",
                        "christlich",
                    ]
                )
                hits.append(
                    {
                        "source": "ddb",
                        "query": q,
                        "id": item_id,
                        "title": str(title)[:300],
                        "provider": str(provider)[:240],
                        "url": str(url)[:500],
                        "keep_signal": keep,
                        "raw_keys": ",".join(list(d.keys())[:15]),
                    }
                )
            time.sleep(0.15)
    return hits


def europeana_search(queries):
    hits = []
    for q in queries:
        u = f"https://api.europeana.eu/record/v2/search.json?wskey=apidemo&query={quote(q)}&rows=50"
        try:
            r = get(u)
        except Exception as e:
            hits.append({"source": "europeana", "query": q, "error": str(e)})
            continue
        (RAW / f"eu_{abs(hash(q)) % 10**8}.json").write_bytes(r.content)
        if r.status_code != 200:
            hits.append({"source": "europeana", "query": q, "error": f"status {r.status_code}"})
            continue
        data = r.json()
        for it in data.get("items") or []:
            title = it.get("title")
            if isinstance(title, list):
                title = " | ".join(map(str, title))
            hits.append(
                {
                    "source": "europeana",
                    "query": q,
                    "id": str(it.get("id") or ""),
                    "title": str(title)[:300],
                    "url": str(it.get("guid") or it.get("link") or "")[:500],
                    "provider": str(it.get("dataProvider") or it.get("provider") or "")[:240],
                }
            )
        time.sleep(0.15)
    return hits


def bsb_static_pages():
    hits = []
    inventory = []
    pages = {
        "koptisch": "https://www.bsb-muenchen.de/sammlungen/orient/sprachen/koptisch/",
        "aethiopisch": "https://www.bsb-muenchen.de/sammlungen/orient/sprachen/aethiopisch/",
        "arabisch": "https://www.bsb-muenchen.de/sammlungen/orient/sprachen/arabisch/",
        "orientalische_hs": "https://www.bsb-muenchen.de/sammlungen/handschriften/sprachenregionen/orientalische-handschriften/",
        "orient": "https://www.bsb-muenchen.de/sammlungen/orient/ueber-die-sammlung/",
    }
    for key, url in pages.items():
        r = get(url)
        html = r.text
        (RAW / f"bsb_{key}.html").write_text(html, encoding="utf-8")
        plain = re.sub(r"<script[\s\S]*?</script>", " ", html, flags=re.I)
        plain = re.sub(r"<[^>]+>", " ", plain)
        plain = re.sub(r"\s+", " ", plain)
        facts = re.findall(r".{0,50}(?:Handschriften|Papyri|Cod\.[A-Za-z]+\.|Bände|Digitalisat).{0,90}", plain)
        inventory.append({"page": key, "url": url, "http": r.status_code, "facts": facts[:25]})
        hits.append(
            {
                "source": "bsb_static",
                "query": key,
                "title": f"BSB Orient page: {key}",
                "url": url,
                "provider": "Bayerische Staatsbibliothek",
                "facts": " || ".join(facts[:8])[:500],
            }
        )
        for bid in sorted(set(re.findall(r"bsb\d{7,}", html, flags=re.I))):
            hits.append(
                {
                    "source": "bsb_iiif",
                    "query": key,
                    "id": bid,
                    "title": bid,
                    "url": f"https://api.digitale-sammlungen.de/iiif/presentation/v2/{bid}/manifest",
                    "view_url": f"https://www.digitale-sammlungen.de/de/view/{bid}",
                    "provider": "Bayerische Staatsbibliothek",
                }
            )
        for href in sorted(set(re.findall(r'href="(https?://[^"]+)"', html))):
            low = href.lower()
            if any(
                k in low
                for k in [
                    "digitale-sammlungen.de/de/view",
                    "digitale-sammlungen.de/de/c/",
                    "cod.copt",
                    "cod.syr",
                    "cod.armen",
                    "cod.aethiop",
                ]
            ):
                hits.append(
                    {
                        "source": "bsb_page_link",
                        "query": key,
                        "title": href.rstrip("/").split("/")[-1][:160],
                        "url": href,
                        "provider": "Bayerische Staatsbibliothek",
                    }
                )
    (OUT / "BSB_PAGE_INVENTORY.json").write_text(json.dumps(inventory, ensure_ascii=False, indent=2), encoding="utf-8")
    return hits


def probe_iiif(hits):
    """Validate IIIF manifests for discovered bsb IDs (cheap HEAD/GET)."""
    out = []
    ids = sorted({h["id"] for h in hits if h.get("source") == "bsb_iiif" and h.get("id")})
    for bid in ids[:80]:
        u = f"https://api.digitale-sammlungen.de/iiif/presentation/v2/{bid}/manifest"
        try:
            r = get(u)
        except Exception as e:
            out.append({"source": "iiif_probe", "id": bid, "url": u, "error": str(e)})
            continue
        ok = r.status_code == 200 and b"@id" in r.content[:2000]
        rec = {"source": "iiif_probe", "id": bid, "url": u, "ok": ok, "http": r.status_code, "bytes": len(r.content)}
        if ok:
            try:
                man = r.json()
                label = man.get("label") or ""
                if isinstance(label, list):
                    label = " | ".join(str(x) for x in label)
                rec["title"] = str(label)[:300]
                rec["view_url"] = f"https://www.digitale-sammlungen.de/de/view/{bid}"
            except Exception:
                pass
            (RAW / f"manifest_{bid}.json").write_bytes(r.content[:200000])
        out.append(rec)
        time.sleep(0.05)
    return out


def main():
    queries = [
        "Cod.copt",
        "Cod.syr",
        "Cod.armen",
        "Cod.aethiop",
        "koptische Handschrift",
        "syrische Handschrift",
        "armenische Handschrift München",
        "äthiopische Handschrift München",
        "christlich-arabisch München",
        "Garschuni München",
        "Bayerische Staatsbibliothek Koptisch",
        "Bayerische Staatsbibliothek Syrisch",
    ]
    eu_queries = [
        'WHAT:"Cod.copt" AND DATA_PROVIDER:"Bayerische Staatsbibliothek"',
        'Bayerische Staatsbibliothek Coptic',
        'Bayerische Staatsbibliothek Syriac',
        'Cod.aethiop München',
    ]

    all_rows = []
    print("== BSB static ==")
    all_rows.extend(bsb_static_pages())
    print("== DDB ==")
    all_rows.extend(ddb_search(queries))
    print("== Europeana ==")
    all_rows.extend(europeana_search(eu_queries))
    print("== IIIF probe ==")
    all_rows.extend(probe_iiif(all_rows))

    all_rows = dedupe(all_rows)
    errors = [r for r in all_rows if r.get("error")]
    hits = [r for r in all_rows if not r.get("error")]

    # Focused Christian Oriental / BSB
    focused = []
    for r in hits:
        blob = " ".join(str(v) for v in r.values()).lower()
        if any(
            k in blob
            for k in [
                "copt",
                "kopt",
                "syr",
                "armen",
                "aethiop",
                "äthiop",
                "geez",
                "garsch",
                "karsh",
                "christlich-arab",
                "christlicher orient",
                "bayerische staatsbibliothek",
                "bsb",
            ]
        ):
            focused.append(r)

    fields = [
        "source",
        "query",
        "id",
        "title",
        "provider",
        "url",
        "view_url",
        "keep_signal",
        "ok",
        "http",
        "facts",
        "error",
    ]
    for path, rows in [
        (OUT / "BSB_STRONG_HITS.csv", hits),
        (OUT / "BSB_STRONG_CHRISTIAN_ORIENTAL.csv", focused),
    ]:
        with path.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            w.writeheader()
            for r in rows:
                w.writerow(r)

    summary = {
        "hits_total": len(hits),
        "focused": len(focused),
        "errors": len(errors),
        "note": "MDZ HTML search blocked by Anubis bot-wall; used DDB + Europeana + BSB static + IIIF",
        "files": {
            "all": "bayern/bsb_mdz/out/BSB_STRONG_HITS.csv",
            "focus": "bayern/bsb_mdz/out/BSB_STRONG_CHRISTIAN_ORIENTAL.csv",
            "inventory": "bayern/bsb_mdz/out/BSB_PAGE_INVENTORY.json",
        },
    }
    (OUT / "BSB_STRONG_SUMMARY.json").write_text(json.dumps({"summary": summary, "errors": errors[:30], "sample_focus": focused[:40]}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
