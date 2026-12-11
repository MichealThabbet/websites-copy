#!/usr/bin/env python3
"""Reclassify BW Christian hits: Eastern before Western. No network."""
from __future__ import annotations

import csv
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "out"
JSONL = OUT / "BW_CHRISTIAN_HITS.jsonl"

EAST = [
    "koptisch", "coptic", "syrisch", "syriac", "garschuni", "garshuni", "armenisch",
    "armenian", "äthiop", "aethiop", "ethiop", "sahid", "bohair", "orientalisch",
    "orientales", "codices heidelbergenses orientales", "christlich-arab", "byzantin",
    "maurische", "geez",
]
WEST = [
    "missale", "sakramentar", "evangelistar", "graduale", "antiphonar", "psalterium",
    "lateinisch", "latin", "pal. lat", "pal. germ", "cod. pal. lat", "cod. pal. germ",
    "karoling", "ottonisch", "bibel", "biblia", "breviar", "liturg", "kirchenordnung",
    "mittelhochdeutsch", "althochdeutsch",
]


def classify(text: str) -> str:
    t = (text or "").lower()
    e = any(k in t for k in EAST)
    w = any(k in t for k in WEST)
    if e and not w:
        return "eastern"
    if w and not e:
        return "western"
    if e and w:
        return "eastern"
    return "christian_unspecified"


def main():
    rows = []
    if JSONL.exists():
        for line in JSONL.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rows.append(json.loads(line))
    else:
        with (OUT / "BW_CHRISTIAN_HITS.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))

    for r in rows:
        blob = " ".join(
            [
                r.get("title") or "",
                r.get("query") or "",
                r.get("url") or "",
                r.get("facts") or "",
                r.get("source") or "",
                r.get("library_name") or "",
            ]
        )
        r["class"] = classify(blob)
        r["priority_bucket"] = "eastern" if r["class"] == "eastern" else (
            "western" if r["class"] == "western" else r.get("priority_bucket") or "inventory"
        )

    # dedupe
    seen = set()
    out = []
    for r in rows:
        key = (r.get("source"), r.get("library_id"), r.get("id"), r.get("url"), r.get("title"))
        if key in seen:
            continue
        seen.add(key)
        out.append(r)
    order = {"eastern": 0, "christian_unspecified": 1, "western": 2}
    out.sort(key=lambda r: (order.get(r.get("class"), 9), r.get("library_id") or "", r.get("title") or ""))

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

    eastern = [r for r in out if r.get("class") == "eastern"]
    western = [r for r in out if r.get("class") == "western"]
    unspec = [r for r in out if r.get("class") == "christian_unspecified"]
    write(OUT / "BW_CHRISTIAN_HITS.csv", out)
    write(OUT / "BW_CHRISTIAN_EASTERN.csv", eastern)
    write(OUT / "BW_CHRISTIAN_WESTERN.csv", western)

    summary_path = OUT / "BW_CHRISTIAN_SUMMARY.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8")) if summary_path.exists() else {}
    summary["counts"] = {
        "hits_total": len(out),
        "eastern": len(eastern),
        "christian_unspecified": len(unspec),
        "western": len(western),
        "errors": summary.get("counts", {}).get("errors", 0),
    }
    summary["reclassified"] = True
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary["counts"], ensure_ascii=False))


if __name__ == "__main__":
    main()
