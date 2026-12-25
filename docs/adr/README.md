# Architecture Decision Records (ADRs)

This directory tracks all significant architectural, scope, and tooling decisions for this project. Follow `AGENTS.md` when adding or superseding an ADR.

## Current decisions

- [0008](0008-five-tracks.md) extends the original domains to five independent tracks and supersedes the two-track limit in 0006.
- [0009](0009-password-protection.md) governs publication. The JSON paths in 0003 and 0004 are local working files. Only the encrypted snapshot and unlock assets go to Pages.
- [0010](0010-global-easy-first.md) defines the global ranking. It leaves category assignment and retention unchanged.
- [0011](0011-daily-sync-fallback.md) documents the daily schedule, recovery when KPPP is unavailable and how to verify freshness.

## Decision index

| ID | Title | Status | Date |
|----|-------|--------|------|
| [0001](0001-domain-scope-and-filtering.md) | Domain Scope and Two-Stage Operations Filtering | Accepted | 2026-12-25 |
| [0002](0002-kppp-ingestion-and-captcha-handling.md) | KPPP Data Ingestion and CAPTCHA Handling | Accepted | 2026-12-25 |
| [0003](0003-storage-expiry-and-static-portal.md) | Zero-Server Storage, Expiry Pruning, and Static Portal | Accepted | 2026-12-25 |
| [0004](0004-attached-documents-and-cascade-pruning.md) | Attached Tender Documents and Cascade Pruning | Accepted | 2026-12-25 |
| [0005](0005-software-ai-and-security-domain.md) | Extend Scope to Software, AI, Consulting, and Cybersecurity Services | Accepted | 2026-12-25 |
| [0006](0006-track-retention.md) | Keep the Newest 250 Active Tenders per Track | Superseded by 0008 | 2026-12-25 |
| [0007](0007-scheduled-import.md) | Scheduled Public Listing Import | Accepted | 2026-12-25 |
| [0008](0008-five-tracks.md) | Independent AI Training, Government Workshop and Survey Tracks | Accepted | 2026-12-25 |
| [0009](0009-password-protection.md) | Protect Tender Content on Public Static Hosting | Accepted | 2026-12-25 |
| [0010](0010-global-easy-first.md) | Global Easy First View | Accepted | 2026-12-25 |
| [0011](0011-daily-sync-fallback.md) | Daily Sync and Local Recovery | Accepted | 2026-12-25 |
