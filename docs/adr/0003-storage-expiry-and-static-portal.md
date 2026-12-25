# 0003: Zero-Server Storage, Expiry Pruning, and Static Portal

- **Status:** Accepted
- **Date:** 2026-12-25

## Context

The portal should be minimal, free to host on GitHub, automatically keep only active tenders, and let users filter by criteria (canteen, café, hotel, district, EMD, closing date) and run further queries on bidding requirements, pricing model, and dates.

## Decision

1. **Storage:** Store active tenders in a single compact JSON file (`site/data/tenders.json`) plus optional per-tender extracted text/details (`site/data/details/<tender_id>.json`). Do not run an external database server.
2. **Lifecycle (Upsert + Prune):**
   - Each sync merges incoming tenders by `tender_id` (preserving first-seen timestamp and flagging corrigenda/date changes).
   - Any tender with `bid_submission_end_date < current_date (IST)` is automatically removed from `site/data/tenders.json` and its detail file deleted.
   - Raw downloaded PDFs are processed in a temporary directory and never committed to Git.
3. **Static Portal (GitHub Pages):**
   - Plain HTML/CSS/vanilla JS in `site/` loading `data/tenders.json`.
   - Client-side filters: facility type (`Canteen`, `Café / Stall`, `Hotel / Guest House`, `Mess / Catering`), district, department, closing window, and EMD/value range.
   - Detail view: extracted bidding checklist (commercial model, EMD, tender fee, turnover/experience, FSSAI/statutory docs, pre-bid & closing dates), full-text search inside extracted NIT notes, one-click **"Copy Structured Tender Brief"** for follow-up AI/manual Q&A, and a direct link to the official KPPP portal for bid submission.

## Consequences

- **Positive:** Zero hosting cost, fast page loads, trivial backups via Git history, and minimal code to maintain.
- **Trade-offs / Risks:** No server-side user accounts or real-time alerts out of the box (optional RSS/Atom feed or GitHub Actions digest email can be added later if desired).
