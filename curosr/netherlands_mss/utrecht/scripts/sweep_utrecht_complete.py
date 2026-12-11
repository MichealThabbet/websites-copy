#!/usr/bin/env python3
"""Utrecht University Library Special Collections — COMPLETE sweep.

Visual + measured sources (2026-12-10):
  - UU page: ~750 medieval MSS, all digitised; 1000+ post-medieval
  - objects.library.uu.nl/reader/object-list ≈29357 digitised titles (mixed formats)
  - Per item: /reader/{id}/metadata (Type=Manuscript) + /download/{id}/pdf
  - robots.txt disallows /manifest and iipsrv — we do NOT hit those; use metadata+PDF

Domain: Christian; order Eastern → Western inside Christian.
No artificial caps. Resume via out/UTRECHT_RESUME.json.
"""
from __future__ import annotations

import csv
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

try:
    from curl_cffi import requests as cffi_requests
except ImportError:
    cffi_requests = None

import urllib.request

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out"
RAW = ROOT / "raw"
FILES = OUT / "files"
OUT.mkdir(parents=True, exist_ok=True)
RAW.mkdir(parents=True, exist_ok=True)
FILES.mkdir(parents=True, exist_ok=True)

LIST_URL = "https://objects.library.uu.nl/reader/object-list"
BASE = "https://objects.library.uu.nl"
RESUME = OUT / "UTRECHT_RESUME.json"
META_JSONL = OUT / "UTRECHT_ALL_META.jsonl"
MSS_JSONL = OUT / "UTRECHT_MANUSCRIPTS.jsonl"

CHRISTIAN = [
    "christ", "evangel", "bibel", "bible", "psalter", "psalterium", "missale",
    "breviar", "sakrament", "sacrament", "antiphon", "gradual", "liturg",
    "kirchen", "church", "heilig", "saint", "sanct", "martyr", "apostel",
    "theolog", "patrist", "augustin", "hieronym", "gregor", "benedict",
    "horae", "hours", "gebeden", "getijden", "bijbel", "evangeliorum",
    "pontifical", "breviarium", "martyrolog", "rosarium", "pater", "maria",
    "jesu", "christi", "testament", "homilia", "sermon", "predik",
]
EASTERN = [
    "koptisch", "coptic", "syrisch", "syriac", "armenisch", "armenian",
    "äthiop", "aethiop", "ethiop", "orient", "byzantin", "greek", "graec",
    "copticus", "sahid", "bohair", "garschuni",
]
WESTERN = [
    "latin", "latein", "middelnederlands", "dutch", "duits", "german",
    "missale", "breviar", "psalter", "horae", "getijden", "evangelistar",
]


def get(url: str, timeout: int = 60):
    if cffi_requests is not None:
        try:
            return cffi_requests.get(url, impersonate="chrome124", timeout=timeout)
        except Exception:
            pass
    req = urllib.request.Request(url, headers={"User-Agent": "Utrecht-MSS-Harvester/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        class R:
            status_code = resp.status
            content = resp.read()
            headers = dict(resp.headers)

            @property
            def text(self):
                return self.content.decode("utf-8", "replace")

        return R()


def load_resume():
    if RESUME.exists():
        return json.loads(RESUME.read_text(encoding="utf-8"))
    return {
        "list_done": False,
        "meta_done_ids": [],
        "pdf_done_ids": [],
        "errors": [],
        "counts": {},
    }


def save_resume(st):
    # keep meta_done_ids as set-like list truncated write: store as list
    RESUME.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")


def fetch_object_list():
    r = get(LIST_URL, timeout=120)
    (RAW / "object-list.html").write_bytes(r.content)
    if r.status_code != 200:
        raise RuntimeError(f"object-list status {r.status_code}")
    items = []
    for m in re.finditer(
        r'<li class="object-item\s+(object-openaccess|object-oncampus)"\s*>\s*'
        r'<a class="object-link" href="/reader/(20\.500\.14918-\d+)"[^>]*>\s*(.*?)\s*</a>',
        r.text,
        re.I | re.S,
    ):
        access = "open" if "openaccess" in m.group(1).lower() else "campus"
        oid = m.group(2)
        title = re.sub("<[^>]+>", " ", m.group(3))
        title = re.sub(r"\s+", " ", title).strip()
        items.append({"id": oid, "list_title": title, "access": access})
    # dedupe preserve order
    seen = set()
    out = []
    for it in items:
        if it["id"] in seen:
            continue
        seen.add(it["id"])
        out.append(it)
    (OUT / "UTRECHT_OBJECT_LIST.csv").write_text(
        "id,access,list_title\n"
        + "\n".join(f'{i["id"]},{i["access"]},"{i["list_title"].replace(chr(34), chr(39))}"' for i in out),
        encoding="utf-8",
    )
    return out


def parse_metadata(oid: str) -> dict:
    url = f"{BASE}/reader/{oid}/metadata"
    r = get(url, timeout=60)
    if r.status_code != 200:
        return {"id": oid, "error": f"status {r.status_code}", "url": url}
    html = r.text
    fields = {"id": oid, "metadata_url": url}
    for m in re.finditer(
        r"<td><b>([^<]+)</b></td>\s*<td class='md-innertext'>(.*?)</td>",
        html,
        re.I | re.S,
    ):
        lab = m.group(1).strip()
        val = re.sub("<[^>]+>", " ", m.group(2))
        val = re.sub(r"\s+", " ", val).strip()
        fields[lab] = val
    desc = re.search(r'name="description" content="([^"]+)"', html)
    fields["description_meta"] = desc.group(1) if desc else ""
    fields["pdf_url"] = f"{BASE}/download/{oid}/pdf"
    fields["viewer_url"] = f"{BASE}/reader/{oid}"
    return fields


def is_manuscript(rec: dict) -> bool:
    t = (rec.get("Type") or "") + " " + (rec.get("description_meta") or "")
    return "manuscript" in t.lower()


def classify_christian(rec: dict) -> str:
    blob = " ".join(
        str(rec.get(k) or "")
        for k in ["Title", "Annotation", "Type", "description_meta", "list_title", "Call number"]
    ).lower()
    if not any(k in blob for k in CHRISTIAN) and not any(k in blob for k in EASTERN):
        return "non_christian"
    east = any(k in blob for k in EASTERN)
    west = any(k in blob for k in WESTERN)
    if east and not west:
        return "eastern"
    if west and not east:
        return "western"
    if east and west:
        return "eastern"
    return "christian_unspecified"


def download_pdf(oid: str, access: str) -> dict:
    dest = FILES / f"{oid}.pdf"
    if dest.exists() and dest.stat().st_size > 1000:
        return {"id": oid, "pdf": str(dest), "bytes": dest.stat().st_size, "skipped": True}
    url = f"{BASE}/download/{oid}/pdf"
    try:
        r = get(url, timeout=300)
    except Exception as e:
        return {"id": oid, "error": str(e), "access": access}
    if r.status_code != 200 or b"%PDF" not in r.content[:20] and not (r.headers.get("content-type", "").startswith("application/pdf")):
        # some servers omit %PDF in first bytes via wrapper; still save if content-type pdf
        ctype = ""
        try:
            ctype = r.headers.get("content-type", "")
        except Exception:
            pass
        if r.status_code != 200:
            return {"id": oid, "error": f"status {r.status_code}", "access": access}
        if "pdf" not in ctype.lower() and not r.content.startswith(b"%PDF"):
            return {"id": oid, "error": f"not_pdf ctype={ctype}", "access": access}
    dest.write_bytes(r.content)
    return {"id": oid, "pdf": str(dest), "bytes": len(r.content), "access": access}


def export_csvs(all_meta_path: Path, mss_path: Path):
    mss = []
    if mss_path.exists():
        with mss_path.open(encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    mss.append(json.loads(line))
    # dedupe by id keep last
    by_id = {}
    for r in mss:
        by_id[r.get("id")] = r
    rows = list(by_id.values())
    christ = [r for r in rows if r.get("christian_class") and r["christian_class"] != "non_christian"]
    eastern = [r for r in christ if r.get("christian_class") == "eastern"]
    western = [r for r in christ if r.get("christian_class") == "western"]
    unspec = [r for r in christ if r.get("christian_class") == "christian_unspecified"]

    cols = [
        "id", "Title", "Type", "Year", "Call number", "access", "christian_class",
        "viewer_url", "metadata_url", "pdf_url", "pdf_bytes", "Annotation",
    ]

    def write(path, subset):
        with path.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            for r in subset:
                w.writerow({c: r.get(c, "") for c in cols})

    write(OUT / "UTRECHT_MANUSCRIPTS.csv", rows)
    write(OUT / "UTRECHT_CHRISTIAN.csv", christ)
    write(OUT / "UTRECHT_CHRISTIAN_EASTERN.csv", eastern)
    write(OUT / "UTRECHT_CHRISTIAN_WESTERN.csv", western)

    summary = {
        "library": "Universiteitsbibliotheek Utrecht — Special Collections",
        "portal": LIST_URL,
        "official_claim_seen_on_page": {
            "medieval_mss_approx": "750 (UU collections/manuscripts page)",
            "post_medieval_mss_approx": "1000+ (same page)",
            "libguide_medieval_approx": "700",
        },
        "measured": {
            "digitised_titles_on_object_list": None,
            "metadata_fetched": None,
            "manuscripts_type": len(rows),
            "christian_total": len(christ),
            "christian_eastern": len(eastern),
            "christian_unspecified": len(unspec),
            "christian_western": len(western),
            "pdfs_downloaded": len([r for r in rows if r.get("pdf_bytes")]),
        },
        "files": {
            "object_list": "netherlands_mss/utrecht/out/UTRECHT_OBJECT_LIST.csv",
            "manuscripts": "netherlands_mss/utrecht/out/UTRECHT_MANUSCRIPTS.csv",
            "christian": "netherlands_mss/utrecht/out/UTRECHT_CHRISTIAN.csv",
            "pdf_dir": "netherlands_mss/utrecht/out/files/",
        },
        "note_ar": "العد المقاس من Type=Manuscript على بوابة objects. ادعاء الموقع ≈750 وسيط + 1000+ حديث. الملفات=PDF المفتوح (robots تمنع IIIF tiles).",
    }
    return summary, rows, christ


def main():
    fresh = "--fresh" in sys.argv
    meta_only = "--meta-only" in sys.argv
    workers = 6
    for a in sys.argv:
        if a.startswith("--workers="):
            workers = int(a.split("=", 1)[1])

    if fresh:
        for p in [RESUME, META_JSONL, MSS_JSONL, OUT / "UTRECHT_OBJECT_LIST.csv"]:
            if p.exists():
                p.unlink()

    st = load_resume()
    done_meta = set(st.get("meta_done_ids") or [])
    done_pdf = set(st.get("pdf_done_ids") or [])

    # 1) object list
    if not st.get("list_done") or not (OUT / "UTRECHT_OBJECT_LIST.csv").exists():
        items = fetch_object_list()
        st["list_done"] = True
        st["counts"]["object_list"] = len(items)
        save_resume(st)
        print(json.dumps({"object_list": len(items)}))
    else:
        items = []
        with (OUT / "UTRECHT_OBJECT_LIST.csv").open(encoding="utf-8") as f:
            next(f, None)
            for line in f:
                parts = line.strip().split(",", 2)
                if len(parts) >= 2:
                    items.append({"id": parts[0], "access": parts[1], "list_title": parts[2].strip('"') if len(parts) > 2 else ""})
        print(json.dumps({"object_list_cached": len(items)}))

    access_map = {i["id"]: i for i in items}

    # 2) metadata for ALL ids
    todo = [i for i in items if i["id"] not in done_meta]
    print(json.dumps({"meta_todo": len(todo), "meta_done": len(done_meta)}))

    def work_meta(it):
        oid = it["id"]
        try:
            rec = parse_metadata(oid)
        except Exception as e:
            return {"id": oid, "error": str(e)}
        rec["access"] = it.get("access")
        rec["list_title"] = it.get("list_title")
        rec["is_manuscript"] = is_manuscript(rec)
        rec["christian_class"] = classify_christian(rec) if rec["is_manuscript"] else "n/a"
        return rec

    batch = 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(work_meta, it): it["id"] for it in todo}
        for fut in as_completed(futs):
            rec = fut.result()
            oid = rec.get("id")
            with META_JSONL.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            if rec.get("is_manuscript"):
                with MSS_JSONL.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            done_meta.add(oid)
            batch += 1
            if batch % 50 == 0:
                st["meta_done_ids"] = list(done_meta)
                st["counts"]["meta_done"] = len(done_meta)
                save_resume(st)
                print(json.dumps({"meta_progress": len(done_meta), "of": len(items)}))
            time.sleep(0.05)

    st["meta_done_ids"] = list(done_meta)
    st["counts"]["meta_done"] = len(done_meta)
    save_resume(st)

    # rebuild manuscripts jsonl cleanly from all meta if needed
    # (append mode may duplicate across resumes — export_csvs dedupes)

    summary, mss_rows, christ = export_csvs(META_JSONL, MSS_JSONL)
    summary["measured"]["digitised_titles_on_object_list"] = len(items)
    summary["measured"]["metadata_fetched"] = len(done_meta)
    (OUT / "UTRECHT_SUMMARY.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"phase": "meta_complete", **summary["measured"]}, ensure_ascii=False))

    if meta_only:
        return

    # 3) download PDFs for manuscripts (open access first, then try campus)
    mss_for_pdf = []
    # reload from MSS_JSONL deduped
    by_id = {}
    if MSS_JSONL.exists():
        with MSS_JSONL.open(encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    r = json.loads(line)
                    by_id[r["id"]] = r
    mss_for_pdf = sorted(by_id.values(), key=lambda r: (0 if r.get("access") == "open" else 1, r.get("id") or ""))
    pdf_todo = [r for r in mss_for_pdf if r["id"] not in done_pdf]
    print(json.dumps({"pdf_todo": len(pdf_todo)}))

    def work_pdf(rec):
        return download_pdf(rec["id"], rec.get("access") or "")

    batch = 0
    with ThreadPoolExecutor(max_workers=max(2, workers // 2)) as ex:
        futs = {ex.submit(work_pdf, r): r["id"] for r in pdf_todo}
        for fut in as_completed(futs):
            res = fut.result()
            oid = res.get("id")
            if res.get("bytes") or res.get("skipped"):
                done_pdf.add(oid)
                # annotate mss jsonl side file
                with (OUT / "UTRECHT_PDF_LOG.jsonl").open("a", encoding="utf-8") as f:
                    f.write(json.dumps(res, ensure_ascii=False) + "\n")
            else:
                st.setdefault("errors", []).append(res)
                with (OUT / "UTRECHT_PDF_LOG.jsonl").open("a", encoding="utf-8") as f:
                    f.write(json.dumps(res, ensure_ascii=False) + "\n")
            batch += 1
            if batch % 10 == 0:
                st["pdf_done_ids"] = list(done_pdf)
                save_resume(st)
                print(json.dumps({"pdf_progress": len(done_pdf), "last": res}))
            time.sleep(0.1)

    st["pdf_done_ids"] = list(done_pdf)
    # merge pdf sizes into manuscripts export
    pdf_bytes = {}
    if (OUT / "UTRECHT_PDF_LOG.jsonl").exists():
        with (OUT / "UTRECHT_PDF_LOG.jsonl").open(encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                r = json.loads(line)
                if r.get("bytes"):
                    pdf_bytes[r["id"]] = r["bytes"]
    # rewrite mss jsonl with pdf_bytes
    if by_id:
        with MSS_JSONL.open("w", encoding="utf-8") as f:
            for oid, rec in by_id.items():
                if oid in pdf_bytes:
                    rec["pdf_bytes"] = pdf_bytes[oid]
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    summary, mss_rows, christ = export_csvs(META_JSONL, MSS_JSONL)
    summary["measured"]["digitised_titles_on_object_list"] = len(items)
    summary["measured"]["metadata_fetched"] = len(done_meta)
    summary["measured"]["pdfs_downloaded"] = len(done_pdf)
    summary["errors_n"] = len(st.get("errors") or [])
    (OUT / "UTRECHT_SUMMARY.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    st["counts"] = summary["measured"]
    save_resume(st)
    print(json.dumps({"phase": "complete", **summary["measured"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
