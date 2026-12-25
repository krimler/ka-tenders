# 0005: Extend Scope to Software, AI, Consulting, and Cybersecurity Services

- **Status:** Accepted
- **Date:** 2026-12-25
- **Extends:** [0001](0001-domain-scope-and-filtering.md)

## Context

In addition to food, beverage, and hospitality operations (ADR-0001), operators also want to track Government of Karnataka KPPP tenders for **software development, AI services, IT/AI consulting, and software/AI cybersecurity**. As with hospitality, hardware procurement and civil works must remain strictly excluded.

## Decision

Extend the `SERVICES`-only classifier in `scripts/filter_tenders.py` and the static portal UI with three new service types:

1. **`Software & AI Build`:** Custom software/web/mobile app development, e-Governance portals, APIs, data platforms, AI/ML, GenAI/LLM, NLP, chatbots, computer vision, and GIS application development.
2. **`AI & IT Consulting`:** Digital transformation advisory, AI strategy/DPR preparation, architecture consulting, and technical PMU consultancy.
3. **`Software & AI Security`:** Application security audits, VAPT (Vulnerability Assessment & Penetration Testing), CERT-In security audits, SOC/SIEM managed services, cloud security, and AI security/red-teaming assessments.

**Hard Exclusions (Preserved):**
- Reject `GOODS` and `WORKS` categories.
- Reject hardware and networking procurement/installation/AMC (laptops, desktops, servers, racks, printers, scanners, toners, CCTV cameras, UPS, LAN/WAN, Wi-Fi, fiber optic/structured cabling, routers, switches, leased lines, bandwidth, network hardware).

## Consequences

- **Positive:** Single minimal portal now covers both Hospitality Operations and Software/AI/Security Services with grouped type filters and the same attached-document search and cascade-pruning pipeline.
- **Trade-offs / Risks:** Broad IT keywords can occasionally match pure hardware AMC or off-the-shelf software license reselling; maintain negative fixtures in `tests/test_pipeline.py` to keep precision high.
