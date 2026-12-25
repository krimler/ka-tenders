# 0010: Global Easy first view

- **Status:** Accepted
- **Date:** 2026-12-25

## Context

Users want to quickly compare entry requirements across all five tracks. KPPP summaries lack deposit and eligibility details.

## Decision

Use the existing public full-view endpoint with the notice ID. Cache deposit, fee, listed criteria and document names with the notice ID. Check the closing date before associating details. Bound daily lookups, prioritize missing records across tracks and stop on rate limits. Leave unavailable details unranked.

A single switch combines tracks without changing retention. Rank complete online checklists by fewer detected entry barriers, then lower bid deposit and earlier close. Show evidence and put incomplete listings last. This is a screening aid and cannot guarantee eligibility or an award.

## Consequences

- **Positive:** Users can compare tenders without visiting each tab.
- **Trade-offs / Risks:** Published checklists may omit conditions in attachments. Keyword matching can miss requirements or flag optional terms. Cached terms may change before the next lookup.
