# 0006: Keep the newest 250 active tenders per track

- **Status:** Accepted
- **Date:** 2026-12-25

## Context

Each service track needs an independent limit so a busy track cannot displace the other.

## Decision

Extend ADR-0003. After merging by tender ID and removing expired entries, keep up to 250 records each for hospitality (including auction leases) and IT (including AI, consulting and security). Apply this on every sync, including prune-only runs.

Rank by publication date, using first-seen date when missing. Break ties by first-seen timestamp and then tender ID, descending. Preserve the portal's closing-date order after selection. Apply ADR-0004 document cleanup to the retained IDs.

## Consequences

- **Positive:** The current index contains at most 500 tenders.
- **Trade-offs / Risks:** Older active listings can disappear before closing. A later import can restore them if space becomes available.
