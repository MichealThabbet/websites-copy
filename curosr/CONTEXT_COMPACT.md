# CONTEXT_COMPACT — load this instead of chat history

## Goal
Harvest Christian MSS in Germany + Mingana free layer. Domain = all Christian; inside it Eastern first → Western second. Free first. Credit-saving scripts > chat probing.

## Owner prefs
Mesho. Arabic OK. Authority=user. No pay pretenses. **CREDIT_SAVE HARD:** `curosr/CREDIT_SAVE_PROTOCOL.md` — scripts > chat; short replies; ≤2 skills. Commit/push branch `cursor/mingana-catalog-f603` → PR#1. Work only under `curosr/`.
When owner asks for a file or a set of files: put them in a `.zip` under `curosr/` and give the **full raw download URL** — do not make him re-ask.
Skills router: `curosr/SESSION_SKILLS.md` (+ `AGENTS.md`, `GENERAL_STRICT…` §9–§10). Default sweeps = scripts only.

## Mingana (Birmingham)
- Free digital Christian≈30 on ePapers (~4784 JPEG, ~1.4GiB). Catalog: `mingana/catalog_full.json`, `MINGANA_CATALOG_AR.md`.
- Physical≈930 Christian (Syriac~660 + Chr.Arab~270); total collection~3k. NOT all online.
- Brill 20867/20869=microfiche SKUs (paid), not open TOC of MSS. Proof: `mingana/BRILL_INDEX_AR.md`.
- Catalogs OCR+shelfmarks: `mingana/CHRISTIAN_SHELFMARKS_FROM_CATALOGUES.json`, `catalogs/`, `raw/`.
- Cadbury imaging paid (£8+£1/img). Email template: `mingana/GET_THE_REST_AR.md`.
- Official: only ~71 MSS digitized (~10k images). Alt search negative: `ALT_SOURCES_CHECK_AR.md`.
- Do NOT claim rest is freely downloadable.

## Germany
- National ranked libs+keywords zip: `germany_mss/national/DE_CHRISTIAN_MSS_NATIONAL_PACKAGE.zip` (also `curosr/DE_CHRISTIAN_MSS_NATIONAL_PACKAGE.zip`). CSV 70 ranked; keywords ~25k verified+expanded.
- 16 states order: `germany_mss/STATES_ORDER_AR.md`. Next-session prompt: `germany_mss/NEXT_SESSION_PROMPT_AR.md`.
- Search dict ~532568 DE terms: `germany_mss/dict/DE_SEARCH_DICT_FULL.txt` (40k was example only).
- Priority: Christian domain; Eastern → Western inside it.
- BW: COMPLETE reachable OAI: BLB 2850 + Heidelberg 22609 + Freiburg `/oai` Hs 7948. Hits≈3210 after reclassify. Device close left: WLB+Tübingen+Qalamos via `baden_wuerttemberg/scripts/run_bw_device_close.py`.
- Bayern CSV 22: `germany_mss/bayern/BY_LIBRARIES_MUSEUMS.csv`. Top=BSB München.
- BSB lesson: MDZ HTML search Anubis-botwalled from cloud IPs. Use `bayern/scripts/sweep_bsb_strong.py` (DDB+Europeana+BSB static+IIIF). Out≈199 rows: `bayern/bsb_mdz/out/BSB_STRONG_CHRISTIAN_ORIENTAL.csv`.
- CE learning: `docs/solutions/workflow_issues/mdz-anubis-botwall-use-ddb-iiif.md`. AGENTS.md points to `docs/solutions/`.

## Utrecht (NL)
- Portal objects.library.uu.nl; official page ~750 medieval + 1000+ post-medieval.
- Measured: see `netherlands_mss/utrecht/out/UTRECHT_SUMMARY.json` (29357 digitised titles; Manuscripts + Christian counts there).
- Package zip: `netherlands_mss/utrecht/UTRECHT_SWEEP_PACKAGE.zip`

- EN5 package (US/UK/CA/AU/NZ libs + Egyptian Christian keywords): `english_mss/EN5_CHRISTIAN_MSS_PACKAGE.zip` / `curosr/EN5_CHRISTIAN_MSS_PACKAGE.zip`.

## Next
1. Finish Utrecht PDF downloads if still running; then Berlin.
2. Optional: download Mingana 30 free if user says.
3. Paid rest only via Cadbury/institution — no paywall bypass.

## Forbidden dead-ends
vHMML/Vatican/LOC per user; Brill as free gallery; stationery shops as “libraries”; unpaid full Mingana dump.
