#!/usr/bin/env python3
"""BW (Baden-Württemberg) Christian manuscript sweep — credit-efficient.

Scope: Christian domain only.
Order inside Christian: Eastern first, then Western.
Sources that work from cloud IPs (measured 2026-12-10):
  - library static pages from BW_LIBRARIES_MUSEUMS.csv
  - Europeana API (demo key)
  - BLB Karlsruhe OAI (Identify OK) with Christian keyword gate
Skipped / known dead from this environment:
  - DDB API → 403
  - WLB digital OAI → Anubis bot-wall
  - Qalamos HTML → security wall / tiny stub
  - Freiburg digioai.cgi → 404
  - Full Heidelberg handschriften OAI → too large / not Christian-filtered
  - Gemini-style all-Handschrift OAI dump → rejected
"""
from __future__ import annotations

import csv
import json
import re
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote

try:
    from curl_cffi import requests as cffi_requests
except ImportError:
    cffi_requests = None

import urllib.request

ROOT = Path(__file__).resolve().parents[1]
CSV_LIBS = ROOT / "BW_LIBRARIES_MUSEUMS.csv"
RAW = ROOT / "raw" / "sweep_bw_christian"
OUT = ROOT / "out"
RAW.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)

OAI_NS = {"oai": "http://www.openarchives.org/OAI/2.0/", "dc": "http://purl.org/dc/elements/1.1/"}

# Christian domain gate (NOT bare "Handschrift" — that is manuscript, not Christian)
CHRISTIAN = [
    "christlich",
    "christian",
    "bibel",
    "bible",
    "evangel",
    "psalter",
    "kirchen",
    "kloster",
    "heiligen",
    "patrist",
    "liturg",
    "missale",
    "sakrament",
    "antiphon",
    "gradual",
    "breviar",
    "homiliar",
    "perikop",
    "testament",
    "apostel",
    "martyr",
    "hagiograph",
    "theolog",
    "genesi",  # e.g. De Genesi — patristic
    "augustin",
    "hieronym",
    "gregor",
    "benedict",
]

MANUSCRIPT = [
    "handschrift",
    "manuscript",
    "codex",
    "cod.",
    "ms.",
    "mss",
    "fragment",
    "pergament",
    "papierhandschrift",
]

EASTERN = [
    "koptisch",
    "coptic",
    "syrisch",
    "syriac",
    "garschuni",
    "garshuni",
    "christlich-arab",
    "christian arab",
    "armenisch",
    "armenian",
    "äthiop",
    "aethiop",
    "ethiop",
    "geez",
    "ge'ez",
    "bohair",
    "sahid",
    "orientalisch",
    "orient",
    "nestoria",
    "jakobit",
    "maronit",
    "thomaschrist",
    "melkit",
    "arabisch-christ",
]

WESTERN = [
    "lateinisch",
    "latin",
    "althochdeutsch",
    "mittelhochdeutsch",
    "evangelistar",
    "sakramentar",
    "missale",
    "graduale",
    "antiphonar",
    "psalterium",
    "biblia latina",
    "karoling",
    "ottonisch",
    "gotische handschrift",
]

# Short Europeana query packs (city/token + term). Kept small on purpose.
EU_EAST = [
    "Koptisch",
    "Syrisch",
    "Armenisch",
    "Äthiopisch",
    "christlich-arabisch",
    "orientalische Handschriften",
]
EU_WEST = [
    "lateinische Bibel Handschrift",
    "Evangelistar",
    "Sakramentar",
    "mittelalterlicher Psalter",
    "Missale Handschrift",
]


def get(url: str, timeout: int = 40):
    """Prefer curl_cffi chrome impersonation; fall back to urllib."""
    if cffi_requests is not None:
        try:
            return cffi_requests.get(url, impersonate="chrome124", timeout=timeout)
        except Exception:
            pass
    req = urllib.request.Request(url, headers={"User-Agent": "BW-Christian-Harvester/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        class R:
            status_code = resp.status
            content = resp.read()
            headers = dict(resp.headers)

            @property
            def text(self):
                return self.content.decode("utf-8", "replace")

            def json(self):
                return json.loads(self.content)

        return R()


def norm_join(parts):
    return " ".join(p for p in parts if p).lower()


def is_christian(text: str) -> bool:
    t = text.lower()
    if any(k in t for k in CHRISTIAN):
        return True
    # Eastern Christian language tags imply Christian domain for this harvest
    if any(k in t for k in EASTERN):
        return True
    return False


def classify(text: str) -> str:
    t = text.lower()
    if not is_christian(t):
        return "non_christian"
    east = any(k in t for k in EASTERN)
    west = any(k in t for k in WESTERN)
    if east and not west:
        return "eastern"
    if west and not east:
        return "western"
    if east and west:
        return "eastern"  # eastern wins on ties per owner priority
    return "christian_unspecified"


def load_libs():
    rows = []
    with CSV_LIBS.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if (r.get("keep") or "").strip().lower() == "yes":
                rows.append(r)
    return rows


def eu_search(lib: dict, queries: list[str], bucket: str, errors: list):
    hits = []
    place = lib.get("city") or ""
    name = lib.get("name_de") or ""
    # short place token matches Europeana better than long official names
    place_token = (place.split("/")[0].strip() or name.split()[0]).replace(" im Breisgau", "")
    for q in queries:
        full = f"{q} {place_token}"
        url = (
            "https://api.europeana.eu/record/v2/search.json"
            f"?wskey=apidemo&query={quote(full)}&rows=40&profile=standard"
        )
        try:
            r = get(url)
            RAW.joinpath(f"eu_{lib['id']}_{bucket}_{abs(hash(full)) % 10**8}.json").write_bytes(r.content)
            if r.status_code != 200:
                errors.append({"source": "europeana", "lib": lib["id"], "query": full, "error": f"status {r.status_code}"})
                continue
            data = r.json()
        except Exception as e:
            errors.append({"source": "europeana", "lib": lib["id"], "query": full, "error": str(e)})
            continue
        for it in data.get("items") or []:
            title = it.get("title") or []
            if isinstance(title, list):
                title_s = " | ".join(map(str, title))
            else:
                title_s = str(title)
            dc = it.get("dcDescription") or []
            desc = " | ".join(map(str, dc)) if isinstance(dc, list) else str(dc)
            provider = it.get("dataProvider") or it.get("provider") or []
            if isinstance(provider, list):
                provider_s = " | ".join(map(str, provider))
            else:
                provider_s = str(provider)
            link = ""
            gui = it.get("guid") or it.get("link") or ""
            if isinstance(gui, list):
                link = str(gui[0]) if gui else ""
            else:
                link = str(gui)
            blob = norm_join([title_s, desc, provider_s, full, place])
            # Drop clear non-manuscript / non-Christian noise (museum posters, ceramics, modern lit)
            noise = [
                "imam ali",
                "abu'l fazl",
                "keramik",
                "lackschild",
                "poster mit",
                "markaris",
                "blau-weiß",
                "reitermotiv",
                "begegnungsbesuch",
            ]
            if any(n in blob for n in noise) and not any(
                k in blob for k in ["handschrift", "manuscript", "codex", "koptisch", "syrisch", "evangel", "missale"]
            ):
                continue
            if not is_christian(blob) and not any(k in blob for k in MANUSCRIPT):
                continue
            # Eastern pack: keep manuscript-ish or explicit Christian-Oriental language
            if bucket == "eastern":
                if not (
                    any(k in blob for k in MANUSCRIPT)
                    or any(k in blob for k in ["koptisch", "syrisch", "armenisch", "äthiop", "aethiop", "garschuni", "sahid", "bohair"])
                    or "christlich" in blob
                ):
                    continue
            cls = classify(blob)
            if cls == "non_christian":
                cls = "eastern" if bucket == "eastern" else "western"
            hits.append(
                {
                    "source": "europeana",
                    "library_id": lib["id"],
                    "library_name": name,
                    "city": place,
                    "query": full,
                    "priority_bucket": bucket,
                    "class": cls,
                    "id": it.get("id") or "",
                    "title": title_s[:400],
                    "provider": provider_s[:240],
                    "url": link[:500],
                    "iiif_manifest": "",
                }
            )
        time.sleep(0.25)
    return hits


def static_page(lib: dict, errors: list):
    hits = []
    url = (lib.get("url") or "").strip()
    if not url:
        return hits
    try:
        r = get(url)
        raw_path = RAW / f"static_{lib['id']}.html"
        raw_path.write_bytes(r.content)
        if r.status_code != 200:
            errors.append({"source": "static", "lib": lib["id"], "url": url, "error": f"status {r.status_code}"})
            return hits
        html = r.text
    except Exception as e:
        errors.append({"source": "static", "lib": lib["id"], "url": url, "error": str(e)})
        return hits

    plain = re.sub(r"<script[\s\S]*?</script>", " ", html, flags=re.I)
    plain = re.sub(r"<style[\s\S]*?</style>", " ", plain, flags=re.I)
    plain = re.sub(r"<[^>]+>", " ", plain)
    plain = re.sub(r"\s+", " ", plain)
    facts = re.findall(
        r".{0,40}(?:Handschrift|Cod\.|Orient|Koptisch|Syrisch|Armenisch|Äthiop|Christlich|Bibel|Evangel).{0,80}",
        plain,
        flags=re.I,
    )
    blob = norm_join([lib.get("name_de", ""), lib.get("eastern_note", ""), lib.get("western_note", ""), " ".join(facts[:12]), "christlich handschrift"])
    # force christian domain for official Hs/Orient collection pages listed in CSV
    cls = classify(blob + " christlich handschrift")
    if (lib.get("christian_general") or "").lower() == "yes":
        if cls == "non_christian":
            cls = "christian_unspecified"
        if (lib.get("eastern_christian") or "").lower() in {"yes", "partial", "low"} and cls == "christian_unspecified":
            # eastern signal from CSV inventory
            if (lib.get("eastern_christian") or "").lower() in {"yes", "partial"}:
                cls = "eastern"
            elif (lib.get("western_christian") or "").lower() == "yes":
                cls = "western"
    hits.append(
        {
            "source": "static_page",
            "library_id": lib["id"],
            "library_name": lib.get("name_de", ""),
            "city": lib.get("city", ""),
            "query": "csv_url",
            "priority_bucket": "inventory",
            "class": cls,
            "id": lib["id"],
            "title": f"Collection page: {lib.get('name_de', '')}"[:400],
            "provider": lib.get("name_de", ""),
            "url": url,
            "iiif_manifest": "",
            "facts": " || ".join(facts[:8])[:600],
        }
    )
    # extract promising links
    for href in sorted(set(re.findall(r'href="(https?://[^"]+)"', html))):
        low = href.lower()
        if not any(
            k in low
            for k in [
                "handschrift",
                "manuscript",
                "orient",
                "kopt",
                "syr",
                "cod.",
                "diglit",
                "opendigi",
                "iiif",
                "qalamos",
            ]
        ):
            continue
        cls2 = classify(href + " " + " ".join(facts[:5]) + " christlich handschrift")
        if cls2 == "non_christian" and "orient" not in low:
            continue
        if "orient" in low and cls2 == "non_christian":
            cls2 = "eastern"
        hits.append(
            {
                "source": "static_link",
                "library_id": lib["id"],
                "library_name": lib.get("name_de", ""),
                "city": lib.get("city", ""),
                "query": "link_extract",
                "priority_bucket": "inventory",
                "class": cls2 if cls2 != "non_christian" else "christian_unspecified",
                "id": href.rstrip("/").split("/")[-1][:120],
                "title": href.rstrip("/").split("/")[-1][:400],
                "provider": lib.get("name_de", ""),
                "url": href[:500],
                "iiif_manifest": href if "manifest" in low else "",
            }
        )
    time.sleep(0.2)
    return hits


def blb_oai_christian(lib: dict, errors: list, max_pages: int = 8):
    """Limited OAI pull for BLB only — Christian gate, hard page cap."""
    if lib.get("id") != "bw-05":
        return []
    hits = []
    base = "https://digital.blb-karlsruhe.de/oai/"
    token = None
    page = 0
    while page < max_pages:
        page += 1
        if token:
            url = f"{base}?verb=ListRecords&resumptionToken={quote(token)}"
        else:
            url = f"{base}?verb=ListRecords&metadataPrefix=oai_dc"
        try:
            r = get(url, timeout=50)
            RAW.joinpath(f"blb_oai_p{page}.xml").write_bytes(r.content[:500000])
            if r.status_code != 200:
                errors.append({"source": "blb_oai", "page": page, "error": f"status {r.status_code}"})
                break
            # Anubis HTML?
            if b"Making sure you're not a bot" in r.content[:2000]:
                errors.append({"source": "blb_oai", "page": page, "error": "anubis_botwall"})
                break
            root = ET.fromstring(r.content)
        except Exception as e:
            errors.append({"source": "blb_oai", "page": page, "error": str(e)})
            break

        err = root.find(".//oai:error", OAI_NS)
        if err is not None:
            errors.append({"source": "blb_oai", "page": page, "error": f"{err.attrib.get('code')} {err.text}"})
            break

        batch = 0
        for rec in root.findall(".//oai:record", OAI_NS):
            header = rec.find("oai:header", OAI_NS)
            if header is None or header.attrib.get("status") == "deleted":
                continue
            oid_el = header.find("oai:identifier", OAI_NS)
            if oid_el is None or not oid_el.text:
                continue
            meta = rec.find("oai:metadata", OAI_NS)
            if meta is None:
                continue

            def texts(tag):
                return [e.text.strip() for e in meta.findall(f".//dc:{tag}", OAI_NS) if e.text and e.text.strip()]

            titles, subjects, types, idents, descs = texts("title"), texts("subject"), texts("type"), texts("identifier"), texts("description")
            blob = norm_join(titles + subjects + types + idents + descs)
            if not is_christian(blob):
                continue
            if not any(k in blob for k in MANUSCRIPT):
                continue
            # drop music / administrative false friends unless explicitly Christian
            if "mus. hs" in blob or "musicalien" in blob or "concertino" in blob:
                if not any(k in blob for k in ["kirche", "kirchen", "geistlich", "choral", "gregorian"]):
                    continue
            cls = classify(blob)
            if cls == "non_christian":
                continue
            local = oid_el.text.split(":")[-1]
            hits.append(
                {
                    "source": "blb_oai",
                    "library_id": lib["id"],
                    "library_name": lib.get("name_de", ""),
                    "city": lib.get("city", ""),
                    "query": f"oai_page_{page}",
                    "priority_bucket": "eastern" if cls == "eastern" else "western",
                    "class": cls,
                    "id": local,
                    "title": " | ".join(titles)[:400],
                    "provider": "Badische Landesbibliothek",
                    "url": f"https://digital.blb-karlsruhe.de/id/{local}",
                    "iiif_manifest": f"https://digital.blb-karlsruhe.de/i3f/v20/{local}/manifest",
                }
            )
            batch += 1

        tok_el = root.find(".//oai:resumptionToken", OAI_NS)
        if tok_el is not None and tok_el.text and tok_el.text.strip():
            token = tok_el.text.strip()
            time.sleep(0.6)
            if batch == 0 and page >= 3:
                # no Christian hits in early pages — stop early to save credits
                break
        else:
            break
    return hits


def dedupe(rows):
    seen = set()
    out = []
    for r in rows:
        key = (r.get("source"), r.get("library_id"), r.get("id") or "", r.get("url") or "", r.get("title") or "")
        if key in seen:
            continue
        seen.add(key)
        out.append(r)
    return out


def write_csv(path: Path, rows: list[dict], cols: list[str]):
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in cols})


def main():
    libs = load_libs()
    errors = []
    rows = []

    # 1) static inventory pages (cheap, authoritative for holdings notes)
    for lib in libs:
        rows.extend(static_page(lib, errors))

    # 2) Europeana — Eastern pack first, then Western
    for lib in libs:
        rows.extend(eu_search(lib, EU_EAST, "eastern", errors))
    for lib in libs:
        rows.extend(eu_search(lib, EU_WEST, "western", errors))

    # 3) BLB limited Christian OAI only
    blb = next((x for x in libs if x["id"] == "bw-05"), None)
    if blb:
        rows.extend(blb_oai_christian(blb, errors))

    rows = dedupe(rows)
    # sort: eastern → christian_unspecified → western
    order = {"eastern": 0, "christian_unspecified": 1, "western": 2}
    rows.sort(key=lambda r: (order.get(r.get("class"), 9), r.get("library_id") or "", r.get("title") or ""))

    cols = [
        "class",
        "priority_bucket",
        "source",
        "library_id",
        "library_name",
        "city",
        "id",
        "title",
        "provider",
        "url",
        "iiif_manifest",
        "query",
        "facts",
    ]
    eastern = [r for r in rows if r.get("class") == "eastern"]
    western = [r for r in rows if r.get("class") == "western"]
    unspecified = [r for r in rows if r.get("class") == "christian_unspecified"]

    write_csv(OUT / "BW_CHRISTIAN_HITS.csv", rows, cols)
    write_csv(OUT / "BW_CHRISTIAN_EASTERN.csv", eastern, cols)
    write_csv(OUT / "BW_CHRISTIAN_WESTERN.csv", western, cols)

    summary = {
        "state": "Baden-Württemberg",
        "priority": {"domain": "christian", "order": ["eastern", "western"]},
        "libraries_swept": [x["id"] for x in libs],
        "counts": {
            "hits_total": len(rows),
            "eastern": len(eastern),
            "christian_unspecified": len(unspecified),
            "western": len(western),
            "errors": len(errors),
        },
        "sources_used": sorted({r.get("source") for r in rows}),
        "sources_skipped_known_dead": [
            "ddb_api_403",
            "wlb_oai_anubis",
            "qalamos_botwall",
            "freiburg_digioai_404",
            "full_heidelberg_handschriften_oai",
            "gemini_all_mss_oai_dump",
        ],
        "files": {
            "all": "baden_wuerttemberg/out/BW_CHRISTIAN_HITS.csv",
            "eastern": "baden_wuerttemberg/out/BW_CHRISTIAN_EASTERN.csv",
            "western": "baden_wuerttemberg/out/BW_CHRISTIAN_WESTERN.csv",
        },
        "errors": errors[:40],
    }
    (OUT / "BW_CHRISTIAN_SUMMARY.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary["counts"], ensure_ascii=False))


if __name__ == "__main__":
    main()
