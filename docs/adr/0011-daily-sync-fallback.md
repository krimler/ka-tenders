# 0011: Daily sync and local recovery

- **Status:** Accepted
- **Date:** 2026-12-25
- **Extends:** [0007](0007-scheduled-import.md), [0009](0009-password-protection.md) and [0010](0010-global-easy-first.md)

## Context

The GitHub runner timed out on both KPPP searches while the same public endpoints worked from the operator’s Mac. Pages still deployed a valid cached index. A successful deployment alone cannot establish data freshness.

## Decision

Use GitHub Actions as the primary scheduler. Keep a separate device-only Codex automation on the operator’s Mac to retry missed or incomplete imports.

| Time (IST) | Responsibility |
|---|---|
| 06:00 | The scheduled workflow tests the code, restores the encrypted snapshot, fetches Services and Auctions independently, prunes, validates, encrypts and deploys. |
| 07:00 | The local automation checks today’s live fetch logs. If both feeds reported `ok`, it exits. Otherwise it retries from a clean checkout on the Mac. |

Check the actual sync step for `Services` and `Auctions` results. Unit tests also print simulated feed statuses. A `partial` or `unavailable` feed can leave coverage incomplete. Preserve unexpired records during outages and report gaps. A deployment timestamp records a run, not necessarily a successful fetch.

On local recovery, verify the checkout before using the password. Restore with `node scripts/portal.mjs restore`, run `python3 scripts/sync_tenders.py --live`, test and validate. If a feed recovers, seal with `node scripts/portal.mjs seal`, commit only `gate/portal.bin` and push without force. Dispatch `sync-tenders.yml` with `deploy_only=true` so the runner prunes and publishes the recovered snapshot without repeating the failed fetch. Verify the deployed lock screen and the absence of public plaintext data.

Checklist availability is separate from listing availability. Each eligible live run attempts up to 24 lookups across tracks, checking a 100-second budget before starting each request. It uses the KPPP notice ID and verifies the deadline. A changed notice ID or deadline invalidates cached details. Missing checklists can take multiple runs to populate.

## Consequences

- The portal remains usable during KPPP outages. The local fallback depends on the Mac, Codex scheduling, network access and valid credentials. Cloning the repository does not install that automation.
- Both environments need the same password. Restrict it to restore and seal operations. During rotation, update the local credential and Actions secret together with the newly encrypted snapshot.
- GitHub Pages serves only `gate/`. The source, unlock screen, encrypted file and historical public snapshots remain publicly accessible.
