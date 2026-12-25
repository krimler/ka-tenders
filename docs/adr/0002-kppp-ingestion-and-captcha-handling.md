# 0002: KPPP Data Ingestion and CAPTCHA Handling

- **Status:** Accepted
- **Date:** 2026-12-25

## Context

KPPP (`kppp.karnataka.gov.in`) is an Angular + Spring Boot web application. Public visitors can browse live tenders and view tender documents without logging in, but the web UI's "Live Tenders -> Search Tenders" screen presents a **Security Check (CAPTCHA)** before returning results.

We want a scheduled GitHub Actions workflow (`sync-tenders.yml`) that periodically fetches new/updated tenders and prunes expired ones with minimal code and reliable maintenance.

## Decision (Option A)

We ran a minimal technical spike (`scripts/probe_kppp.py`) to inspect:

1. Whether KPPP exposes public, un-captchad JSON search/detail endpoints or an open-data/OCDS feed.
2. Whether tender detail pages and NIT document downloads are directly accessible by tender ID without an active CAPTCHA session.
3. Rate limits, headers, and response formats.

We selected Option A after verifying that the public Services request with status PUBLISHED returned 1,477 listings. Public auction summaries also returned JSON. See ADR-0007 for limits and fallback behavior.

- **Option A (Preferred if available):** Direct HTTP requests from GitHub Actions to public KPPP JSON/open-data endpoints.
- **Option B (If CAPTCHA blocks unattended CI):** Lightweight local sync CLI (human solves one session CAPTCHA on-demand or via scheduled local run) that writes `site/data/tenders.json` and pushes to GitHub, while GitHub Actions handles validation, expiry pruning, and GitHub Pages deployment.

## Spike Findings (2026-12-25)

1. **TLS Chain:** `kppp.karnataka.gov.in` triggers `SSL: CERTIFICATE_VERIFY_FAILED (unable to get local issuer certificate)` in both `python3` and `curl` (incomplete intermediate CA chain). Production code should bundle the official intermediate CA cert via `SSL_CERT_FILE` rather than disabling TLS verification.
2. **Discovered Public Endpoints** (base: `https://kppp.karnataka.gov.in/supplier-registration-service/v1/api/portal-service`):
   - `GET /metrics/get-portal-metrics` — returned HTTP 200 JSON without CAPTCHA (`liveTenders: 2`, suggesting off-hours/maintenance at probe time).
   - `POST /services/search-eproc-tenders?page={p}&size={s}&order-by-tender-publish=true` — validates JSON body (`category` required; HTTP 400 if omitted) without CAPTCHA rejection, then returned HTTP 503 on `{"category": "SERVICES"}`.
   - `POST /search/auction-search?page={p}&pageSize={s}` — validates JSON body (`auctionStatus` required; HTTP 400 if omitted), then returned HTTP 503 on `{"auctionStatus": "PUBLISHED"}`.
   - Detail & document routes identified in frontend bundle:
     - `GET /{id}/service-tender-full-view`
     - `GET /{id}/get-services-tender-general-info`
     - `GET /{id}/get-services-tender-files`
     - `GET /{id}/services-tender-file/{fileId}/download-file`
     - `GET /{id}/services-tender-corrigendums`

## Consequences

- **Positive:** Structured JSON endpoints exist for both search and full tender details/files, avoiding brittle HTML scraping.
- **Trade-offs / Risks:** HTTP 503 responses still occur. Keep TLS verification enabled and report unavailable feeds.
