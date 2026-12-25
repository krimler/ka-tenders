# 0007: Scheduled public listing import

- **Status:** Accepted
- **Date:** 2026-12-25

## Context

KPPP returned 1,477 published services with the status filter. Auction summaries lack deadlines. The two feeds sometimes fail independently.

## Decision

Use option A from ADR-0002. Fetch published lists over verified HTTPS, pace requests, paginate and stop on repeated pages or errors. Convert KPPP dates to ISO dates in IST. Require a verified closing date for each live listing. Only consider hospitality premises leases for auctions. Keep sample data out of production.

Record each feed's status in the index under feeds. Show incomplete coverage on the site. Keep unexpired records during outages and run pruning even when both feeds fail. Use GitHub Actions for daily sync and Pages deployment.

## Consequences

- **Positive:** A single failed feed no longer prevents the other from updating.
- **Trade-offs / Risks:** Missing dates or a CAPTCHA can limit coverage. Never attempt to automate a security check. Listings can remain until expiry after a withdrawal.
