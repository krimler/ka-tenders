#!/usr/bin/env python3
"""Upsert active KPPP hospitality tenders and prune expired ones (ADR-0002, ADR-0003).

Usage:
    python3 scripts/sync_tenders.py --input path/to/raw.json
    python3 scripts/sync_tenders.py --live [--insecure]
    python3 scripts/sync_tenders.py --prune-only
"""

from __future__ import annotations

import argparse
import json
import ssl
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from extract_docs import prune_orphan_docs, safe_doc_stem
from filter_tenders import classify_tender

IST = timezone(timedelta(hours=5, minutes=30))
KPPP_HOST = "https://kppp.karnataka.gov.in"
KPPP_API_PATH = "/supplier-registration-service/v1/api/portal-service"
DEFAULT_OUTPUT = Path(__file__).resolve().parent.parent / "site" / "data" / "tenders.json"


def today_ist() -> str:
    return datetime.now(IST).strftime("%Y-%m-%d")


def is_expired(closing_date: str, ref_date: str) -> bool:
    if not closing_date:
        return False
    return closing_date[:10] < ref_date


def fetch_kppp_page(endpoint: str, payload: dict, insecure: bool = False) -> list[dict]:
    ctx = ssl._create_unverified_context() if insecure else ssl.create_default_context()
    url = f"{KPPP_HOST}{KPPP_API_PATH}/{endpoint}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; Karnataka-Hospitality-Tenders/0.1)",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Origin": KPPP_HOST,
            "Referer": f"{KPPP_HOST}/",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, context=ctx, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return data if isinstance(data, list) else data.get("content", [])


def normalize_record(raw: dict, facility: str, now_iso: str) -> dict:
    closing = str(raw.get("bid_submission_end_date") or raw.get("tenderClosureDate") or "")[:10]
    tender_id = str(raw.get("tender_id") or raw.get("tenderNumber") or raw.get("id") or "").strip()
    return {
        "tender_id": tender_id,
        "title": str(raw.get("title") or raw.get("tenderTitle") or "").strip(),
        "department": str(raw.get("department") or raw.get("deptName") or "").strip(),
        "district": str(raw.get("district") or raw.get("location") or "Karnataka").strip(),
        "category": str(raw.get("category") or "SERVICES").strip().upper(),
        "facility_type": facility,
        "commercial_model": str(raw.get("commercial_model") or "Refer NIT").strip(),
        "estimated_value_inr": raw.get("estimated_value_inr"),
        "emd_inr": raw.get("emd_inr"),
        "tender_fee_inr": raw.get("tender_fee_inr"),
        "published_date": str(raw.get("published_date") or raw.get("publishedDate") or "")[:10],
        "pre_bid_date": str(raw.get("pre_bid_date") or "")[:10],
        "bid_submission_end_date": closing,
        "eligibility": raw.get("eligibility") or [],
        "nit_highlights": str(raw.get("nit_highlights") or raw.get("scope") or "").strip(),
        "attachments": raw.get("attachments") or [],
        "docs_file": raw.get("docs_file") or f"data/docs/{safe_doc_stem(tender_id)}.json",
        "portal_url": str(raw.get("portal_url") or KPPP_HOST),
        "first_seen_at": raw.get("first_seen_at") or now_iso,
        "last_updated_at": now_iso,
    }


def merge_and_prune(existing: list[dict], incoming: list[dict], ref_date: str, now_iso: str) -> list[dict]:
    by_id: dict[str, dict] = {}
    for item in existing:
        tid = item.get("tender_id")
        if tid and not is_expired(item.get("bid_submission_end_date", ""), ref_date):
            by_id[tid] = item

    for raw in incoming:
        facility = classify_tender(raw)
        if not facility:
            continue
        rec = normalize_record(raw, facility, now_iso)
        if not rec["tender_id"] or is_expired(rec["bid_submission_end_date"], ref_date):
            continue
        if rec["tender_id"] in by_id:
            rec["first_seen_at"] = by_id[rec["tender_id"]].get("first_seen_at", now_iso)
        by_id[rec["tender_id"]] = rec

    return sorted(by_id.values(), key=lambda r: (r["bid_submission_end_date"] or "9999-12-31", r["tender_id"]))


def load_store(path: Path) -> dict:
    if not path.exists():
        return {"source": "kppp.karnataka.gov.in", "source_mode": "live", "updated_at": "", "tenders": []}
    return json.loads(path.read_text(encoding="utf-8"))


def save_store(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync and prune Karnataka hospitality tenders.")
    parser.add_argument("--input", type=Path, help="Optional JSON file of raw tenders to ingest.")
    parser.add_argument("--live", action="store_true", help="Attempt live fetch from KPPP public API.")
    parser.add_argument("--prune-only", action="store_true", help="Only prune expired tenders.")
    parser.add_argument("--insecure", action="store_true", help="Skip TLS verification for KPPP probe/sync.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Output JSON store path.")
    args = parser.parse_args()

    store = load_store(args.output)
    incoming: list[dict] = []
    source_mode = store.get("source_mode", "sample")

    if args.input:
        incoming = json.loads(args.input.read_text(encoding="utf-8"))
        source_mode = "file"
    elif args.live and not args.prune_only:
        try:
            services = fetch_kppp_page(
                "services/search-eproc-tenders?page=0&size=50&order-by-tender-publish=true",
                {"category": "SERVICES"},
                insecure=args.insecure,
            )
            auctions = fetch_kppp_page(
                "search/auction-search?page=0&pageSize=50",
                {"auctionStatus": "PUBLISHED"},
                insecure=args.insecure,
            )
            incoming = services + auctions
            source_mode = "live"
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as exc:
            print(f"WARN: Live KPPP fetch unavailable ({exc}); keeping active records and pruning expired only.", file=sys.stderr)

    now_iso = datetime.now(IST).isoformat(timespec="seconds")
    ref_date = today_ist()
    before_count = len(store.get("tenders", []))
    updated = merge_and_prune(store.get("tenders", []), incoming, ref_date, now_iso)

    store.update({
        "source": "kppp.karnataka.gov.in",
        "source_mode": source_mode,
        "updated_at": now_iso,
        "active_count": len(updated),
        "tenders": updated,
    })
    save_store(args.output, store)
    docs_dir = args.output.parent / "docs"
    active_ids = {t["tender_id"] for t in updated}
    removed_docs = prune_orphan_docs(active_ids, docs_dir)
    print(
        f"Sync complete: {before_count} -> {len(updated)} active tenders, "
        f"pruned {len(removed_docs)} orphan doc file(s) (ref_date={ref_date}, mode={source_mode})."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
