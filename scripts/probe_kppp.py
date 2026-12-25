#!/usr/bin/env python3
"""Minimal zero-dependency spike to inspect KPPP public endpoints & CAPTCHA gates.

Usage:
    python3 scripts/probe_kppp.py
"""

from __future__ import annotations

import re
import ssl
import sys
import urllib.error
import urllib.request

BASE_URL = "https://kppp.karnataka.gov.in"
USER_AGENT = "Mozilla/5.0 (compatible; KPPP-Scope-Probe/0.1)"


def fetch(url: str, timeout: int = 15, insecure: bool = False) -> tuple[int, dict[str, str], str]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    ctx = ssl._create_unverified_context() if insecure else ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            headers = {k.lower(): v for k, v in resp.headers.items()}
            body = resp.read().decode("utf-8", errors="replace")
            return resp.status, headers, body
    except urllib.error.HTTPError as err:
        body = err.read().decode("utf-8", errors="replace") if err.fp else ""
        return err.code, {k.lower(): v for k, v in err.headers.items()}, body
    except Exception as exc:
        return 0, {}, f"ERROR: {exc}"


def main() -> int:
    insecure = "--insecure" in sys.argv[1:]
    print(f"Probing {BASE_URL} (tls_verify={not insecure}) ...")
    status, headers, html = fetch(BASE_URL, insecure=insecure)
    print(f"GET {BASE_URL} -> HTTP {status} (content-type: {headers.get('content-type', 'n/a')})")
    if status == 0:
        print(html)
        return 1

    # Extract script bundle URLs from the Angular index page to locate API base paths.
    scripts = re.findall(r'<script[^>]+src="([^"]+)"', html)
    print(f"Found {len(scripts)} script tags:")
    for src in scripts[:10]:
        print(f"  - {src}")

    # Probe main JS bundle(s) for API path hints (read-only inspection).
    main_bundles = [s for s in scripts if "main" in s or "runtime" in s or "config" in s]
    api_hints: set[str] = set()
    for bundle in main_bundles[:3]:
        bundle_url = bundle if bundle.startswith("http") else f"{BASE_URL}/{bundle.lstrip('/')}"
        b_status, _, b_body = fetch(bundle_url, insecure=insecure)
        print(f"GET {bundle_url} -> HTTP {b_status} ({len(b_body)} bytes)")
        if b_status == 200:
            for match in re.findall(r'["\'](/[a-zA-Z0-9_/-]*(?:tender|auction|captcha|search|public|portal)[a-zA-Z0-9_/-]*)["\']', b_body, re.I):
                if len(match) < 120:
                    api_hints.add(match)

    if api_hints:
        print(f"\nDiscovered {len(api_hints)} candidate endpoint/route strings (showing up to 40):")
        for hint in sorted(api_hints)[:40]:
            print(f"  - {hint}")
    else:
        print("\nNo obvious endpoint strings found in top-level bundles (may be lazy-loaded chunks).")

    return 0


if __name__ == "__main__":
    sys.exit(main())
