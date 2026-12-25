# AGENTS.md

Guidelines for humans and AI coding agents working in this repository.

## 1. Mission & Strict Scope

Build a minimal, zero-server GitHub Pages portal that tracks **active Government of Karnataka tenders** from the **Karnataka Public Procurement Portal (KPPP)** (`kppp.karnataka.gov.in`) strictly for five service tracks:

- **Include — Hospitality Operations & Leasing (ADR-0001):** Running, operating, managing, or leasing canteens, cafés, coffee/tea counters, refreshment stalls, food courts, hostel/institutional messes, catering services, and hotels, guest houses, circuit houses, or tourist lodges.
- **Include — Software, AI & Security Services (ADR-0005):** Building software/web/mobile apps or AI/ML/GenAI systems, IT/AI consulting & advisory, and software/AI cybersecurity (VAPT, CERT-In audits, app security, SOC, AI security assessments).
- **Include — AI Training, Government Workshops and Surveys (ADR-0008):** Three separate Services tracks. Keep at most 250 active listings per track across all five tracks.
- **Exclude (Hard Boundary):**
  - Any **Goods / Supply / Hardware / Networking** tender (groceries, utensils, kitchen equipment, furniture, linens, laptops, desktops, servers, racks, printers, CCTV, UPS, LAN/WAN, Wi-Fi, fiber/structured cabling, routers, switches, leased lines, networking infrastructure).
  - Any **Civil Works / Maintenance** tender (building, renovating, or repairing structures).
- **Portal Categories:** Only ingest **Services** tenders and **e-Auction** premises leases. Skip **Works** and **Goods**.

## 2. Minimal-Code Philosophy

- Prefer Python 3 standard library for scripts; add a third-party dependency only when justified in an ADR (e.g., `pypdf` for NIT PDF extraction).
- Keep each script single-purpose and small (< 200 lines where practical).
- Keep the web portal static (`site/` — plain HTML, CSS, and vanilla JS). Do not introduce frontend build frameworks or database servers without an accepted ADR.
- Never duplicate logic across scripts; share tiny pure helpers when needed.

## 3. ADR-First Workflow

All architectural, data-source, schema, dependency, or scope decisions MUST follow the Architecture Decision Record process in `docs/adr/`:

1. Check `docs/adr/README.md` before proposing structural changes.
2. Copy `docs/adr/0000-template.md` to `docs/adr/NNNN-short-title.md` with status `Proposed`.
3. Update `docs/adr/README.md` index.
4. Once agreed or verified via spike, change status to `Accepted` and implement.
5. Never silently rewrite an `Accepted` ADR—create a new ADR that marks the old one `Superseded by NNNN`.

## 4. Data Lifecycle & Repository Hygiene

- **Upsert & Prune:** Every sync run upserts active tenders by `tender_id` and removes tenders whose `bid_submission_end_date` has passed.
- **No Raw Binaries in Git:** Never commit downloaded NIT PDFs/DOCX/XLSX files. Store only compact structured JSON (`site/data/tenders.json` and per-tender extracted metadata/text) and link back to the official KPPP listing.
- **Compliance:** Respect KPPP terms and rate limits. Do not ship brittle CAPTCHA-bypass hacks in CI; document ingestion constraints transparently in ADR-0002.

## 5. Verification Before Committing

- Run unit tests / filter verification on positive (canteen/café/hotel operation) and negative (canteen supply/construction) fixtures.
- Confirm `site/data/tenders.json` validates against the schema and contains zero expired tenders.
- Confirm no raw temporary PDFs or secrets are staged.
