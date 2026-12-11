---
title: MDZ HTML search is Anubis-botwalled; sweep BSB via DDB + IIIF instead
date: 2026-12-10
category: workflow_issues
module: curosr/germany_mss/bayern/bsb_mdz
problem_type: tooling_decision
component: manuscript_harvest
severity: medium
applies_when:
  - "Sweeping Bayerische Staatsbibliothek / MDZ digital collections from a Cloud Agent or datacenter IP"
  - "Building credit-efficient batch scripts for German library manuscript discovery"
retire_when: "MDZ HTML/search endpoints accept automated clients without Anubis challenge (re-check with a HEAD/GET to digitale-sammlungen.de/de/search)"
tags: [bayern, bsb, mdz, anubis, ddb, iiif, scraping, credit-saving]
---

# MDZ HTML search is Anubis-botwalled; sweep BSB via DDB + IIIF instead

## Context
Bayern's strongest target is BSB München + MDZ. A naive HTML search against `digitale-sammlungen.de` from this agent IP returns an Anubis challenge page (`Making sure you're not a bot!`) instead of results, so chatty browser-style probing burns Cursor credits and yields near-zero hits.

## Guidance
1. Do **not** rely on MDZ HTML search pages from Cloud Agent IPs.
2. Use the batch script `curosr/germany_mss/bayern/scripts/sweep_bsb_strong.py` which:
   - Parses BSB static Orient language pages (these return full HTML)
   - Queries Deutsche Digitale Bibliothek API
   - Queries Europeana API
   - Probes `api.digitale-sammlungen.de/iiif/presentation/v2/{bsbId}/manifest` when `bsb…` IDs appear
3. Write CSV/JSON under `curosr/germany_mss/bayern/bsb_mdz/out/` and commit; avoid multi-round manual probing in chat.
4. Keep German search keywords in `curosr/germany_mss/dict/` and state CSVs (`bayern/BY_LIBRARIES_MUSEUMS.csv`) as the map; scripts do the sweep.

## Why This Matters
Rediscovering the Anubis wall mid-session wastes subscription credits and stalls the Germany sweep. The rejected approach (MDZ HTML) looks like the official path but is a dead end from this environment; the working path is already coded.

## When to Apply
- Any new BSB/MDZ harvest or “strongest library” script run in this repo
- Before inventing a Playwright/Anubis-bypass rabbit hole for MDZ search
- When prioritizing credit-efficient automation over interactive exploration

## Examples
**Before (failed):** GET `https://www.digitale-sammlungen.de/de/search?query=Cod.copt` → ~7KB Anubis HTML, 0 manuscript hits.

**After (works):** `python3 curosr/germany_mss/bayern/scripts/sweep_bsb_strong.py` → `BSB_STRONG_CHRISTIAN_ORIENTAL.csv` with ~199 focused rows including IIIF manifests such as `bsb00008257`.

## Related
- `curosr/germany_mss/bayern/scripts/sweep_bsb_strong.py`
- `curosr/germany_mss/bayern/bsb_mdz/out/BSB_STRONG_SUMMARY.json`
- `curosr/germany_mss/bayern/BY_LIBRARIES_MUSEUMS.csv`
