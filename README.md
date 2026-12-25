# Karnataka KPPP Services Portal (Canteen & IT)

A minimal, zero-server GitHub Pages portal that periodically syncs active **Government of Karnataka (KPPP)** tenders across two tracks—automatically pruning expired listings and their attached document files so operators can filter and search bidding details in one place.

Each sync keeps the newest 250 active hospitality tenders and the newest 250 active IT tenders (500 maximum). Publication date determines recency, with first-seen date as a fallback. Older entries and their extracted documents are removed when a track exceeds its limit.

## Tracks & Scope

- **Source:** Karnataka Public Procurement Portal ([kppp.karnataka.gov.in](https://kppp.karnataka.gov.in))
- **Canteen & Hospitality Operations (ADR-0001):** Running, managing, or leasing canteens, cafés, tea/snacks stalls, refreshment rooms, food courts, hostel/hospital messes, catering services, and hotels/guest houses (`SERVICES` and `AUCTION`).
- **IT, AI & Security Services (ADR-0005):** Custom software & AI builds, AI/IT consulting, and software/AI cybersecurity audits (`VAPT`, `CERT-In`, appsec, AI red-teaming) (`SERVICES` only).
- **Hard Exclusions:** Goods/supply purchases, civil works, and all hardware & networking tenders (laptops, servers, racks, printers, CCTV, UPS, LAN/WAN, Wi-Fi, cabling, routers, switches, leased lines, bandwidth).

## Repository Layout

- `AGENTS.md` — Coding, scope, and ADR-first workflow rules.
- `docs/adr/` — Architecture Decision Records (`0000`–`0006`).
- `scripts/probe_kppp.py` — Zero-dependency KPPP endpoint probe.
- `scripts/filter_tenders.py` — Operations/services classifier and hard exclusions.
- `scripts/extract_docs.py` — Attached document text extractor and cascade orphan pruner.
- `scripts/sync_tenders.py` — Upserts active tenders, prunes expired entries, and cascade-deletes orphaned doc files.
- `tests/test_pipeline.py` — Unit tests for classification, expiry pruning, and cascade doc deletion.
- `site/` — Static GitHub Pages portal (`index.html`, `styles.css`, `app.js`, `data/tenders.json`, `data/docs/*.json`).
- `.github/workflows/sync-tenders.yml` — Daily 06:00 IST sync, prune, commit, and GitHub Pages deploy.

[Open the portal](https://krimler.github.io/ka-tenders/) · [Check scheduled runs](https://github.com/krimler/ka-tenders/actions)

The daily 06:00 IST job checks public KPPP listings. A partial or unavailable feed means coverage may be incomplete. Previously collected tenders remain until expiry or eviction. Verify the exact cutoff time and attachments on KPPP using the tender number. Automated document extraction is separate from listing sync.

## Local Development

```bash
# Run tests
python3 -m unittest discover -s tests -v

# Preview locally
python3 -m http.server 8000 --bind 127.0.0.1 -d site

# Prune expired tenders & orphan doc files
python3 scripts/sync_tenders.py --prune-only

# Attempt live KPPP sync
python3 scripts/sync_tenders.py --live
```
