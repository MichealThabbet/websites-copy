#!/usr/bin/env python3
"""Run on Mesho's working device to close BW 100%: WLB + Tübingen + Qalamos.

Cloud IPs hit Anubis/timeout/security walls. This script exhausts those channels
locally with the same Christian→Eastern→Western rules and resume file.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "out"
OUT.mkdir(parents=True, exist_ok=True)

# Reuse the main harvester's OAI exhaust by monkey-patching endpoints via env-less inline call.
# Device targets:
TARGETS = [
    {
        "id": "oai_wlb",
        "lib": "bw-03",
        "base": "https://digital.wlb-stuttgart.de/oai/",
        "set": None,
        "note": "WLB — expect success on residential IP",
    },
    {
        "id": "oai_tueb",
        "lib": "bw-02",
        "base": "https://idb.ub.uni-tuebingen.de/oai/",
        "set": None,
        "note": "Tübingen OpenDigi",
    },
    {
        "id": "qalamos_hint",
        "note": "Open https://www.qalamos.net/ while logged-in/residential, export de_21/de_24/de_25 Christian shelfmarks to out/QALAMOS_BW_SHELFMARKS.csv",
    },
]


def main():
    print("BW device close — run on your PC (not cloud).")
    for t in TARGETS:
        print("-", t["id"], t.get("note", ""))
    # Invoke main sweep after injecting device-only channels via a small wrapper state file
    marker = OUT / "BW_DEVICE_CLOSE_TODO.json"
    marker.write_text(json.dumps({"targets": TARGETS, "status": "run_on_device"}, ensure_ascii=False, indent=2), encoding="utf-8")
    # Try WLB + Tübingen OAI immediately (will work on device)
    code = f"""
import sys
sys.path.insert(0, r'{HERE}')
from sweep_bw_christian import load_libs, load_state, save_state, oai_list_records, export_csvs, europeana_exhaustive, EU_EAST, EU_WEST
import json
from pathlib import Path
libs={{r['id']: r for r in load_libs()}}
st=load_state()
oai_list_records('https://digital.wlb-stuttgart.de/oai/', None, 'oai_wlb_all', libs['bw-03'], st)
oai_list_records('https://idb.ub.uni-tuebingen.de/oai/', None, 'oai_tueb_all', libs['bw-02'], st)
# extra Europeana city packs already covered; re-export
rows,e,w=export_csvs()
summary={{'device_close': True, 'counts': {{'hits_total': len(rows), 'eastern': len(e), 'western': len(w)}}, 'channels': st.get('channels'), 'incomplete': st.get('incomplete')}}
Path(r'{OUT}/BW_DEVICE_CLOSE_SUMMARY.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(summary['counts'], ensure_ascii=False))
if st.get('incomplete'):
    raise SystemExit(2)
"""
    r = subprocess.run([sys.executable, "-c", code], cwd=str(ROOT))
    raise SystemExit(r.returncode)


if __name__ == "__main__":
    main()
