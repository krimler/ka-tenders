# AGENTS.md

Guidelines for humans and AI coding agents working in this repository.

## 1. Mission & Strict Scope

Build a minimal, zero-server GitHub Pages portal that tracks **active Government of Karnataka tenders** from the **Karnataka Public Procurement Portal (KPPP)** (`kppp.karnataka.gov.in`) strictly for five service tracks:

- **Include — Hospitality Operations & Leasing (ADR-0001):** Running, operating, managing, or leasing canteens, cafés, coffee/tea counters, refreshment stalls, food courts, hostel/institutional messes, catering services, and hotels, guest houses, circuit houses, or tourist lodges.
- **Include — Software, AI & Security Services (ADR-0005):** Building software/web/mobile apps or AI/ML/GenAI systems, IT/AI consulting & advisory, and software/AI cybersecurity (VAPT, CERT-In audits, app security, SOC, AI security assessments).
- **AI Training** covers instruction in AI, machine learning and generative AI.
- **Government Workshops** covers public training, skill development and capacity building. Exclude staffing-only notices and incidental references to workshop buildings.
- **Surveys** covers field studies, digital crop surveys, GIS mapping and technical survey consulting. Exclude actual civil execution and maintenance.
- **Exclude (Hard Boundary):**
  - Any **Goods / Supply / Hardware / Networking** tender (groceries, utensils, kitchen equipment, furniture, linens, laptops, desktops, servers, racks, printers, CCTV, UPS, LAN/WAN, Wi-Fi, fiber/structured cabling, routers, switches, leased lines, networking infrastructure).
  - Any **Civil Works / Maintenance** tender (building, renovating, or repairing structures).
- **Portal Categories:** All five tracks accept **Services**. Only hospitality accepts **e-Auction** premises leases. Skip **Works** and **Goods**.
- Assign each tender to one track by primary deliverable under [ADR-0008](docs/adr/0008-five-tracks.md). Keep the Python classification and browser tabs aligned. AI teaching takes precedence over general training. Survey assignments take precedence over supporting software.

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

## 4. Data lifecycle and global ranking

- Merge by `tender_id`, preserve first-seen time and remove listings whose closing date is before today in IST. Keep the newest 250 active records independently per track (1,250 total). Use publication date with first-seen fallback. Break ties by first-seen time and ID descending. Prune orphan document records after retention.
- Default to closing-date order. **Easy first** combines all five tracks without changing retention. Switching it off returns to the previous tab. It is a view, not a sixth track.
- Rank by fewer detected requirement types (turnover, experience, certifications, financial capacity and specialist team), then lower EMD and earlier closing. Show the reasons. Put missing or generic checklists and unknown deposits last. Never interpret an unknown EMD as zero or promise eligibility. Check original KPPP notices before bidding.
- Use verified HTTPS and paced public requests. Respect rate limits and security checks. Never automate CAPTCHA bypass. See [ADR-0010](docs/adr/0010-global-easy-first.md) for screening and [ADR-0011](docs/adr/0011-daily-sync-fallback.md) for recovery.

## 5. Encrypted publishing and daily sync

- Edit plain HTML, CSS and JavaScript in `site/`. Keep decrypted JSON and extracted document text under ignored `site/data/`. Never commit plaintext listings, raw downloads, password files or secrets.
- Publish only `gate/`. Its public unlock screen decrypts `gate/portal.bin` in memory. This encrypted bundle is the only generated data file to commit. The public repository still contains historical snapshots from before encryption.
- Use Node.js 22+ for `node scripts/portal.mjs restore` and `node scripts/portal.mjs seal`. Supply `PORTAL_PASSWORD` only to those commands through a trusted environment. Never print it, embed it in client code or store it in browser storage.
- GitHub Actions runs daily at 06:00 IST. A device-only Codex automation checks at 07:00 IST and retries missed or incomplete feeds. Check both live feed statuses separately from deployment success. Preserve active cached records on failure.
- After a verified local recovery, push only the sealed snapshot and dispatch `sync-tenders.yml` with `deploy_only=true`. The workflow still prunes, validates and encrypts. A normal push alone does not deploy.

## 6. Verification before committing

1. Run `python3 -m unittest discover -s tests -v` and `node tests/ranking.mjs`. Cover all five tracks, supply and construction exclusions, retention, expiry, document cleanup and incomplete checklists.
2. Run `python3 scripts/validate.py` on a restored local index. Confirm unique IDs, category limits and zero expired listings. Never substitute sample data for a missing production index.
3. Check `git diff --cached --check` and `git diff --cached --stat`. Verify that no credentials, plaintext data or temporary downloads are staged.
4. For UI or publishing changes, test unlocking, global ranking, return to the prior tab and relocking. After deployment confirm the public lock screen loads and `data/tenders.json` is unavailable.
