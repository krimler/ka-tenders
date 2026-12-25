# 0008: Independent AI training, government workshop and survey tracks

- **Status:** Accepted
- **Date:** 2026-12-25
- **Supersedes:** 0006

## Context

The owner requested three more categories with the same independent retention policy.

## Decision

Keep hospitality and IT. Add three Services-only tracks for teaching AI skills, government training and workshops, and field, digital and technical surveys. Classify a tender once by its primary deliverable. Prefer AI instruction over general workshops and survey assignments over supporting software. Exclude equipment, civil execution, maintenance, staffing-only notices and incidental mentions such as workshop locations.

On each daily import, file import or prune, deduplicate by tender ID, drop expired listings and retain the newest 250 per track. Rank by publication date or first-seen date if missing, then first-seen time and ID descending. Keep closing-date display order and prune orphan documents under ADR-0004. Use the existing public feed, schedule and facility type field.

## Consequences

- **Positive:** Each tab can hold 250 opportunities independently, up to 1,250 total.
- **Trade-offs / Risks:** A mixed tender appears in one tab. Titles and descriptions may omit teaching or surveying requirements.
