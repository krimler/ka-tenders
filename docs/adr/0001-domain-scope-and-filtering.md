# 0001: Domain Scope and Two-Stage Operations Filtering

- **Status:** Accepted
- **Date:** 2026-12-25

## Context

The Karnataka Public Procurement Portal (KPPP) publishes ~5,000 live tenders across civil works, goods supply, and services. Operators looking to run canteens, cafés, messes, or hotels face heavy noise from unrelated tenders and from tenders that mention "canteen" or "hotel" only to buy supplies (groceries, utensils, furniture, equipment) or perform civil repairs.

## Decision

Restrict the portal strictly to **Food, Beverage, and Hospitality Operations & Leasing** in Karnataka:

1. **Category Gate:** Ingest only KPPP **Services** tenders and **e-Auction** premises leases. Ignore **Works** and **Goods**.
2. **Stage 1 — Keyword & Exclusion Filter (Title/Scope):**
   - **Must match** an operational/hospitality term: `canteen`, `cafeteria`, `cafe`, `café`, `coffee`, `tea stall`, `refreshment`, `food court`, `kiosk`, `mess`, `catering`, `dietary`, `pantry`, `hotel`, `guest house`, `circuit house`, `rest house`, `tourist lodge`, `lodge`, `resort`, `boarding`.
   - **Must not match** supply/works-only patterns unless paired with an explicit operations verb (`running`, `operating`, `operation`, `management`, `leasing`, `license`, `outsourcing`): `supply of`, `purchase of`, `procurement of`, `installation of`, `repair of`, `construction of`, `renovation`, `utensils`, `equipment`, `furniture`, `groceries`, `provisions`, `ration`, `linens`, `cylinders`.
3. **Stage 2 — NIT Document Extraction:** Because the filtered active set is small (tens of tenders rather than thousands), download and parse the NIT/tender PDF for every surviving match to extract commercial model (license fee/rent vs. per-meal rate), EMD, tender fee, turnover/experience requirements, FSSAI/EPF/ESIC clauses, pre-bid/site-visit dates, and submission deadline.

## Consequences

- **Positive:** High signal-to-noise ratio for canteen/café/hotel operators; small dataset allows full NIT parsing for every active listing.
- **Trade-offs / Risks:** Keyword rules may occasionally miss Kannada-only titles or unusual phrasing; maintain a small fixture test suite and tune rules as real KPPP tenders are observed.
- **Future Extension:** Karnataka departments also procure some services via GeM (`gem.gov.in`) under KTPP Rule 3A; the filter module will be kept source-agnostic so GeM can be added in a future ADR if needed.
