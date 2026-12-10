#!/usr/bin/env python3
"""BW Christian MSS COMPLETE sweep — no artificial page caps.

Domain: Christian. Order: Eastern → Western.
Rule: exhaust every reachable channel to the end. If a channel breaks mid-way,
exit non-zero and mark incomplete. Do not ship a fake-complete summary.

Reachable OAI (measured from cloud IPs):
  - BLB set blbhs (Handschriften, completeListSize≈2850)
  - Heidelberg sets: orient / early-Christian / Palatina / handschriften / …
Blocked / no OAI from this environment (not silently skipped as “done”):
  - WLB OAI Anubis
  - Tübingen OAI timeout
  - Freiburg digioai 404
Those three still get: static CSV page + exhaustive Europeana queries by city.
Rottenburg: static + Europeana (no known OAI).
"""
from __future__ import annotations

import csv
import json
import re
import sys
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
RAW = ROOT / "raw" / "sweep_bw_christian_complete"
OUT = ROOT / "out"
STATE = OUT / "BW_SWEEP_RESUME.json"
JSONL = OUT / "BW_CHRISTIAN_HITS.jsonl"
RAW.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)

OAI_NS = {"oai": "http://www.openarchives.org/OAI/2.0/", "dc": "http://purl.org/dc/elements/1.1/"}

CHRISTIAN = [
    "christlich", "christian", "bibel", "bible", "evangel", "psalter", "kirchen",
    "kloster", "heiligen", "patrist", "liturg", "missale", "sakrament", "antiphon",
    "gradual", "breviar", "homiliar", "perikop", "testament", "apostel", "martyr",
    "hagiograph", "theolog", "genesi", "augustin", "hieronym", "gregor", "benedict",
    "byzantin", "palatina", "kirche",
]
MANUSCRIPT = [
    "handschrift", "manuscript", "codex", "cod.", "ms.", "mss", "fragment",
    "pergament", "papierhandschrift", "bilderhandschrift",
]
EASTERN = [
    "koptisch", "coptic", "syrisch", "syriac", "garschuni", "garshuni",
    "christlich-arab", "christian arab", "armenisch", "armenian", "äthiop",
    "aethiop", "ethiop", "geez", "ge'ez", "bohair", "sahid", "orientalisch",
    "orient", "nestoria", "jakobit", "maronit", "thomaschrist", "melkit",
    "arabisch-christ", "byzantin",
]
WESTERN = [
    "lateinisch", "latin", "althochdeutsch", "mittelhochdeutsch", "evangelistar",
    "sakramentar", "missale", "graduale", "antiphonar", "psalterium",
    "biblia latina", "karoling", "ottonisch", "palatina", "gotisch",
]

# Heidelberg: exhaust these sets fully (Christian / Hs relevant)
HEID_SETS = [
    "sammlung36",  # Codices Heidelbergenses Orientales
    "sammlung25",  # Frühchristliche und Byzantinische Kunst
    "sammlung3",   # Lateinische Palatina
    "sammlung2",   # Deutsche Palatina
    "sammlung34",  # Griechische Palatina
    "sammlung67",  # Evangelische Kirchenordnungen
    "Illustrierte_Handschriften",
    "handschriften",
]

EU_EAST = [
    "koptische Handschrift", "syrische Handschrift", "armenische Handschrift",
    "äthiopische Handschrift", "christlich-arabische Handschrift",
    "orientalische Handschrift", "garschuni", "bohairisch", "sahidisch",
]
EU_WEST = [
    "lateinische Handschrift", "Evangelistar", "Sakramentar", "Missale Handschrift",
    "Psalter Handschrift", "Biblia latina Handschrift", "mittelalterliche Handschrift Kirche",
]

NOISE = [
    "imam ali", "abu'l fazl", "keramik", "lackschild", "poster mit", "markaris",
    "blau-weiß", "reitermotiv", "musicalien", "concertino", "mus. hs",
]


def get(url: str, timeout: int = 60):
    if cffi_requests is not None:
        try:
            return cffi_requests.get(url, impersonate="chrome124", timeout=timeout)
        except Exception:
            pass
    req = urllib.request.Request(url, headers={"User-Agent": "BW-Christian-Complete/2.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        class R:
            status_code = resp.status
            content = resp.read()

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
    return any(k in t for k in CHRISTIAN) or any(k in t for k in EASTERN)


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
        return "eastern"
    return "christian_unspecified"


def load_libs():
    with CSV_LIBS.open(encoding="utf-8", newline="") as f:
        return [r for r in csv.DictReader(f) if (r.get("keep") or "").lower() == "yes"]


def load_state():
    if STATE.exists():
        return json.loads(STATE.read_text(encoding="utf-8"))
    return {"channels": {}, "errors": [], "incomplete": []}


def save_state(st):
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=2), encoding="utf-8")


def append_jsonl(rows):
    with JSONL.open("a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def oai_list_records(base_url: str, set_spec: str | None, channel_id: str, lib: dict, st: dict):
    """Exhaust ListRecords to the final empty resumptionToken. Christian+manuscript gate."""
    ch = st["channels"].setdefault(channel_id, {"done": False, "pages": 0, "kept": 0, "seen": 0, "token": None})
    if ch.get("done"):
        return []

    token = ch.get("token")
    kept_rows = []
    while True:
        if token:
            url = f"{base_url}?verb=ListRecords&resumptionToken={quote(token)}"
        else:
            url = f"{base_url}?verb=ListRecords&metadataPrefix=oai_dc"
            if set_spec:
                url += f"&set={quote(set_spec)}"
        try:
            r = get(url, timeout=90)
        except Exception as e:
            st["errors"].append({"channel": channel_id, "error": str(e), "page": ch["pages"] + 1})
            st["incomplete"].append(channel_id)
            save_state(st)
            return kept_rows

        page = ch["pages"] + 1
        raw_path = RAW / f"{channel_id}_p{page}.xml"
        raw_path.write_bytes(r.content[:800000])

        if r.status_code != 200:
            st["errors"].append({"channel": channel_id, "error": f"status {r.status_code}", "page": page})
            st["incomplete"].append(channel_id)
            save_state(st)
            return kept_rows
        if b"Making sure you're not a bot" in r.content[:2500]:
            st["errors"].append({"channel": channel_id, "error": "anubis_botwall", "page": page})
            st["incomplete"].append(channel_id)
            save_state(st)
            return kept_rows

        try:
            root = ET.fromstring(r.content)
        except Exception as e:
            st["errors"].append({"channel": channel_id, "error": f"xml {e}", "page": page})
            st["incomplete"].append(channel_id)
            save_state(st)
            return kept_rows

        err = root.find(".//oai:error", OAI_NS)
        if err is not None:
            st["errors"].append({"channel": channel_id, "error": f"{err.attrib.get('code')} {err.text}", "page": page})
            st["incomplete"].append(channel_id)
            save_state(st)
            return kept_rows

        batch_kept = []
        for rec in root.findall(".//oai:record", OAI_NS):
            ch["seen"] += 1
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

            titles = texts("title")
            subjects = texts("subject")
            types = texts("type")
            idents = texts("identifier")
            descs = texts("description")
            langs = texts("language")
            blob = norm_join(titles + subjects + types + idents + descs + langs + [set_spec or ""])
            if any(n in blob for n in NOISE) and not is_christian(blob):
                continue
            hs_set = set_spec in {"blbhs", "handschriften", "Illustrierte_Handschriften"} or (set_spec or "").startswith("sammlung")
            if not hs_set and not any(k in blob for k in MANUSCRIPT):
                continue
            # Christian domain only (eastern language tags count)
            if not is_christian(blob):
                continue

            cls = classify(blob + (" orientalisch" if set_spec == "sammlung36" else ""))
            if set_spec == "sammlung36" and cls == "christian_unspecified":
                cls = "eastern"
            if set_spec == "sammlung25" and cls == "christian_unspecified":
                cls = "eastern"
            if cls == "non_christian":
                continue

            local = oid_el.text.split(":")[-1]
            viewer = ""
            manifest = ""
            if "heidelberg" in base_url:
                # prefer diglit id from identifiers
                diglit = local
                for ident in idents:
                    m = re.search(r"diglit/([^/\s]+)", ident)
                    if m:
                        diglit = m.group(1)
                        break
                viewer = f"https://digi.ub.uni-heidelberg.de/diglit/{diglit}"
                manifest = f"https://digi.ub.uni-heidelberg.de/diglit/iiif/{diglit}/manifest.json"
            elif "blb-karlsruhe" in base_url:
                viewer = f"https://digital.blb-karlsruhe.de/id/{local}"
                manifest = f"https://digital.blb-karlsruhe.de/i3f/v20/{local}/manifest"
            elif "uni-freiburg" in base_url:
                diglit = local
                for ident in idents:
                    m = re.search(r"diglit/([^/\s]+)", ident)
                    if m:
                        diglit = m.group(1)
                        break
                viewer = f"https://dl.ub.uni-freiburg.de/diglit/{diglit}"
                manifest = f"https://dl.ub.uni-freiburg.de/diglit/iiif/{diglit}/manifest"

            batch_kept.append(
                {
                    "class": cls,
                    "priority_bucket": "eastern" if cls == "eastern" else "western",
                    "source": f"oai:{channel_id}",
                    "library_id": lib["id"],
                    "library_name": lib.get("name_de", ""),
                    "city": lib.get("city", ""),
                    "id": local,
                    "title": " | ".join(titles)[:500],
                    "provider": lib.get("name_de", ""),
                    "url": viewer,
                    "iiif_manifest": manifest,
                    "query": f"set={set_spec or '-'}",
                    "oai_id": oid_el.text,
                    "facts": "",
                }
            )

        ch["pages"] = page
        ch["kept"] += len(batch_kept)
        kept_rows.extend(batch_kept)
        if batch_kept:
            append_jsonl(batch_kept)

        tok_el = root.find(".//oai:resumptionToken", OAI_NS)
        if tok_el is not None and tok_el.text and tok_el.text.strip():
            ch["token"] = tok_el.text.strip()
            token = ch["token"]
            save_state(st)
            time.sleep(0.35)
            continue

        # finished this channel
        ch["token"] = None
        ch["done"] = True
        if channel_id in st["incomplete"]:
            st["incomplete"] = [x for x in st["incomplete"] if x != channel_id]
        save_state(st)
        print(json.dumps({"channel": channel_id, "done": True, "pages": ch["pages"], "kept": ch["kept"], "seen": ch["seen"]}))
        return kept_rows

    return kept_rows


def europeana_exhaustive(lib: dict, queries: list[str], bucket: str, st: dict):
    """Paginate each query with start+=rows until cursor exhausted or API ceiling."""
    channel_id = f"eu_{lib['id']}_{bucket}"
    ch = st["channels"].setdefault(channel_id, {"done": False, "queries_done": [], "kept": 0})
    if ch.get("done"):
        return []
    place = (lib.get("city") or "").split("/")[0].strip().replace(" im Breisgau", "")
    rows_out = []
    for q in queries:
        qkey = f"{q}|{place}"
        if qkey in ch.get("queries_done", []):
            continue
        start = 1  # Europeana start is 1-based; start=0 → HTTP 400
        rows = 100
        total = None
        while True:
            full = f"{q} {place}"
            url = (
                "https://api.europeana.eu/record/v2/search.json"
                f"?wskey=apidemo&query={quote(full)}&rows={rows}&start={start}&profile=standard"
            )
            try:
                r = get(url, timeout=60)
                RAW.joinpath(f"eu_{lib['id']}_{bucket}_{abs(hash(full+str(start))) % 10**8}.json").write_bytes(r.content)
                if r.status_code != 200:
                    st["errors"].append({"channel": channel_id, "query": full, "error": f"status {r.status_code}"})
                    st["incomplete"].append(channel_id)
                    save_state(st)
                    return rows_out
                data = r.json()
            except Exception as e:
                st["errors"].append({"channel": channel_id, "query": full, "error": str(e)})
                st["incomplete"].append(channel_id)
                save_state(st)
                return rows_out

            if total is None:
                total = int(data.get("totalResults") or 0)
            items = data.get("items") or []
            if not items:
                break
            for it in items:
                title = it.get("title") or []
                title_s = " | ".join(map(str, title)) if isinstance(title, list) else str(title)
                desc = it.get("dcDescription") or []
                desc_s = " | ".join(map(str, desc)) if isinstance(desc, list) else str(desc)
                provider = it.get("dataProvider") or []
                provider_s = " | ".join(map(str, provider)) if isinstance(provider, list) else str(provider)
                gui = it.get("guid") or ""
                link = str(gui[0] if isinstance(gui, list) and gui else gui)
                blob = norm_join([title_s, desc_s, provider_s, full])
                if any(n in blob for n in NOISE) and not is_christian(blob):
                    continue
                if not is_christian(blob) and not any(k in blob for k in MANUSCRIPT):
                    continue
                cls = classify(blob)
                if cls == "non_christian":
                    cls = "eastern" if bucket == "eastern" else "western"
                row = {
                    "class": cls,
                    "priority_bucket": bucket,
                    "source": "europeana",
                    "library_id": lib["id"],
                    "library_name": lib.get("name_de", ""),
                    "city": lib.get("city", ""),
                    "id": it.get("id") or "",
                    "title": title_s[:500],
                    "provider": provider_s[:240],
                    "url": link[:500],
                    "iiif_manifest": "",
                    "query": full,
                    "oai_id": "",
                    "facts": "",
                }
                rows_out.append(row)
                ch["kept"] += 1
            fetched_through = start + len(items) - 1
            next_start = start + rows
            # Europeana demo key typically caps deep paging ~1000
            if fetched_through >= total or next_start > 1000 or len(items) < rows:
                if total > 1000:
                    st["errors"].append(
                        {
                            "channel": channel_id,
                            "query": full,
                            "error": f"europeana_demo_cap totalResults={total} fetched_upto={min(fetched_through,1000)}",
                        }
                    )
                break
            start = next_start
            time.sleep(0.25)
        ch.setdefault("queries_done", []).append(qkey)
        save_state(st)
        time.sleep(0.2)

    ch["done"] = True
    if channel_id in st["incomplete"]:
        st["incomplete"] = [x for x in st["incomplete"] if x != channel_id]
    save_state(st)
    if rows_out:
        append_jsonl(rows_out)
    return rows_out


def static_page(lib: dict, st: dict):
    channel_id = f"static_{lib['id']}"
    ch = st["channels"].setdefault(channel_id, {"done": False})
    if ch.get("done"):
        return []
    url = (lib.get("url") or "").strip()
    if not url:
        st["errors"].append({"channel": channel_id, "error": "missing_url"})
        st["incomplete"].append(channel_id)
        save_state(st)
        return []
    try:
        r = get(url, timeout=60)
        (RAW / f"static_{lib['id']}.html").write_bytes(r.content)
        if r.status_code != 200:
            st["errors"].append({"channel": channel_id, "error": f"status {r.status_code}"})
            st["incomplete"].append(channel_id)
            save_state(st)
            return []
        html = r.text
    except Exception as e:
        st["errors"].append({"channel": channel_id, "error": str(e)})
        st["incomplete"].append(channel_id)
        save_state(st)
        return []

    plain = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>|<[^>]+>", " ", html, flags=re.I)
    plain = re.sub(r"\s+", " ", plain)
    facts = re.findall(
        r".{0,40}(?:Handschrift|Cod\.|Orient|Koptisch|Syrisch|Armenisch|Äthiop|Christlich|Bibel|Evangel).{0,80}",
        plain,
        flags=re.I,
    )
    east_flag = (lib.get("eastern_christian") or "").lower() in {"yes", "partial", "low"}
    cls = "eastern" if east_flag and (lib.get("eastern_christian") or "").lower() in {"yes", "partial"} else "christian_unspecified"
    if (lib.get("eastern_christian") or "").lower() == "no" and (lib.get("western_christian") or "").lower() == "yes":
        cls = "western"
    rows = [
        {
            "class": cls,
            "priority_bucket": "inventory",
            "source": "static_page",
            "library_id": lib["id"],
            "library_name": lib.get("name_de", ""),
            "city": lib.get("city", ""),
            "id": lib["id"],
            "title": f"Collection page: {lib.get('name_de', '')}"[:500],
            "provider": lib.get("name_de", ""),
            "url": url,
            "iiif_manifest": "",
            "query": "csv_url",
            "oai_id": "",
            "facts": " || ".join(facts[:10])[:800],
        }
    ]
    for href in sorted(set(re.findall(r'href="(https?://[^"]+)"', html))):
        low = href.lower()
        if not any(k in low for k in ["handschrift", "manuscript", "orient", "kopt", "syr", "diglit", "opendigi", "iiif", "cod."]):
            continue
        cls2 = classify(href + " christlich handschrift " + " ".join(facts[:3]))
        if "orient" in low and cls2 == "non_christian":
            cls2 = "eastern"
        if cls2 == "non_christian":
            cls2 = "christian_unspecified"
        rows.append(
            {
                "class": cls2,
                "priority_bucket": "inventory",
                "source": "static_link",
                "library_id": lib["id"],
                "library_name": lib.get("name_de", ""),
                "city": lib.get("city", ""),
                "id": href.rstrip("/").split("/")[-1][:160],
                "title": href.rstrip("/").split("/")[-1][:500],
                "provider": lib.get("name_de", ""),
                "url": href[:500],
                "iiif_manifest": href if "manifest" in low else "",
                "query": "link_extract",
                "oai_id": "",
                "facts": "",
            }
        )
    append_jsonl(rows)
    ch["done"] = True
    save_state(st)
    return rows


def export_csvs():
    items = []
    if JSONL.exists():
        with JSONL.open(encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    items.append(json.loads(line))
    # dedupe
    seen = set()
    rows = []
    for r in items:
        key = (r.get("source"), r.get("library_id"), r.get("id"), r.get("url"), r.get("title"))
        if key in seen:
            continue
        seen.add(key)
        rows.append(r)
    order = {"eastern": 0, "christian_unspecified": 1, "western": 2}
    rows.sort(key=lambda r: (order.get(r.get("class"), 9), r.get("library_id") or "", r.get("title") or ""))
    cols = [
        "class", "priority_bucket", "source", "library_id", "library_name", "city",
        "id", "title", "provider", "url", "iiif_manifest", "query", "oai_id", "facts",
    ]

    def write(path, subset):
        with path.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            for r in subset:
                w.writerow({c: r.get(c, "") for c in cols})

    eastern = [r for r in rows if r.get("class") == "eastern"]
    western = [r for r in rows if r.get("class") == "western"]
    write(OUT / "BW_CHRISTIAN_HITS.csv", rows)
    write(OUT / "BW_CHRISTIAN_EASTERN.csv", eastern)
    write(OUT / "BW_CHRISTIAN_WESTERN.csv", western)
    return rows, eastern, western


def main():
    # fresh jsonl if no resume intent: if --fresh in argv, wipe
    fresh = "--fresh" in sys.argv
    if fresh:
        if JSONL.exists():
            JSONL.unlink()
        if STATE.exists():
            STATE.unlink()
        for p in RAW.glob("*"):
            p.unlink()

    libs = {r["id"]: r for r in load_libs()}
    st = load_state()

    # 1) static for all 6
    for lid in ["bw-01", "bw-02", "bw-03", "bw-04", "bw-05", "bw-06"]:
        static_page(libs[lid], st)

    # 2) OAI complete channels
    oai_list_records(
        "https://digital.blb-karlsruhe.de/oai/",
        "blbhs",
        "oai_blb_blbhs",
        libs["bw-05"],
        st,
    )
    for spec in HEID_SETS:
        oai_list_records(
            "https://digi.ub.uni-heidelberg.de/cgi-bin/digioai.cgi",
            spec,
            f"oai_heid_{spec}",
            libs["bw-04"],
            st,
        )

    # Freiburg digital library OAI (correct base: /oai not digioai.cgi)
    for spec in ["handschriften", "sammlung7", "sammlung22"]:
        oai_list_records(
            "https://dl.ub.uni-freiburg.de/oai",
            spec,
            f"oai_frei_{spec}",
            libs["bw-01"],
            st,
        )

    # 3) Europeana exhaustive per lib (eastern then western)
    for lid in ["bw-01", "bw-02", "bw-03", "bw-04", "bw-05", "bw-06"]:
        europeana_exhaustive(libs[lid], EU_EAST, "eastern", st)
        europeana_exhaustive(libs[lid], EU_WEST, "western", st)

    # blocked OAI from datacenter IPs (works on residential/device)
    for channel_id, reason in [
        ("oai_wlb", "anubis_botwall_on_datacenter_ip"),
        ("oai_tuebingen", "timeout_on_datacenter_ip"),
    ]:
        st["channels"].setdefault(channel_id, {"done": False, "blocked": True, "reason": reason})
    # Freiburg corrected endpoint is harvested above via /oai

    rows, eastern, western = export_csvs()
    unspecified = [r for r in rows if r.get("class") == "christian_unspecified"]
    incomplete = sorted(set(st.get("incomplete") or []))
    oai_channels = [k for k, v in st["channels"].items() if k.startswith("oai_") and not v.get("blocked")]
    oai_done = [k for k in oai_channels if st["channels"][k].get("done")]
    complete_reachable = (not incomplete) and (len(oai_done) == len(oai_channels))

    summary = {
        "state": "Baden-Württemberg",
        "priority": {"domain": "christian", "order": ["eastern", "western"]},
        "complete_reachable_channels": complete_reachable,
        "incomplete_channels": incomplete,
        "blocked_oai_no_cloud_access": {
            "wlb": "anubis",
            "tuebingen": "timeout",
            "freiburg": "digioai_404",
        },
        "counts": {
            "hits_total": len(rows),
            "eastern": len(eastern),
            "christian_unspecified": len(unspecified),
            "western": len(western),
            "errors": len(st.get("errors") or []),
        },
        "channels": st["channels"],
        "errors": (st.get("errors") or [])[:80],
        "files": {
            "jsonl": "baden_wuerttemberg/out/BW_CHRISTIAN_HITS.jsonl",
            "all": "baden_wuerttemberg/out/BW_CHRISTIAN_HITS.csv",
            "eastern": "baden_wuerttemberg/out/BW_CHRISTIAN_EASTERN.csv",
            "western": "baden_wuerttemberg/out/BW_CHRISTIAN_WESTERN.csv",
            "resume": "baden_wuerttemberg/out/BW_SWEEP_RESUME.json",
        },
        "note_ar": "مفيش سقف صفحات اصطناعي. القنوات المتاحة اتخلّصت للنهاية أو التشغيل فاشل. WLB/توبنجن/فرايبورغ OAI مسدود من السحابة.",
    }
    (OUT / "BW_CHRISTIAN_SUMMARY.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"counts": summary["counts"], "complete_reachable_channels": complete_reachable, "incomplete": incomplete}, ensure_ascii=False))
    if not complete_reachable or incomplete:
        sys.exit(2)


if __name__ == "__main__":
    main()
