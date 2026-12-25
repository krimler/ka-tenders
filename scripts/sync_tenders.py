#!/usr/bin/env python3
"""Upsert active KPPP hospitality tenders and prune expired ones (ADR-0002, ADR-0003).

Usage:
    python3 scripts/sync_tenders.py --input path/to/raw.json
    python3 scripts/sync_tenders.py --live
    python3 scripts/sync_tenders.py --prune-only
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from criteria import enrich
from kppp import KPPP_HOST, fetch_live
from extract_docs import prune_orphan_docs, safe_doc_stem
from filter_tenders import TRACK_BY_TYPE, classify_tender

TRACK_LIMIT = 250
IST = timezone(timedelta(hours=5, minutes=30))
DEFAULT_OUTPUT = Path(__file__).resolve().parent.parent / "site" / "data" / "tenders.json"


def today_ist() -> str:
    return datetime.now(IST).strftime("%Y-%m-%d")


def is_expired(closing_date: str, ref_date: str) -> bool:
    if not closing_date:
        return False
    return closing_date[:10] < ref_date


def normalize_record(raw: dict, facility: str, now_iso: str) -> dict:
    closing = str(raw.get("bid_submission_end_date") or raw.get("tenderClosureDate") or "")[:10]
    tender_id = str(raw.get("tender_id") or raw.get("tenderNumber") or raw.get("id") or "").strip()
    return {
        "tender_id": tender_id,
        "nit_id": raw.get("nit_id"),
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
        "docs_file": raw.get("docs_file", f"data/docs/{safe_doc_stem(tender_id)}.json"),
        "portal_url": str(raw.get("portal_url") or KPPP_HOST),
        "first_seen_at": raw.get("first_seen_at") or now_iso,
        "last_updated_at": now_iso,
    }


def newest_per_track(records):
    """Keep the newest active records independently for each portal tab (ADR-0008)."""
    def recency(record):
        seen = record.get("first_seen_at") or ""
        return record.get("published_date") or seen[:10], seen, record["tender_id"]

    tracks = defaultdict(list)
    for record in records:
        track = TRACK_BY_TYPE[record["facility_type"]]
        tracks[track].append(record)
    return [item for group in tracks.values()
            for item in sorted(group, key=recency, reverse=True)[:TRACK_LIMIT]]


def merge_and_prune(existing: list[dict], incoming: list[dict], ref_date: str, now_iso: str) -> list[dict]:
    by_id: dict[str, dict] = {}
    for item in existing:
        tid = item.get("tender_id")
        if tid and not is_expired(item.get("bid_submission_end_date", ""), ref_date):
            facility = item["facility_type"]
            if item.get("title") and item.get("category"):
                facility = classify_tender(dict(item, scope=item.get("nit_highlights", "")))
            if facility:
                by_id[tid] = dict(item, facility_type=facility)

    for raw in incoming:
        facility = classify_tender(raw)
        if not facility:
            continue
        rec = normalize_record(raw, facility, now_iso)
        if is_expired(rec["bid_submission_end_date"], ref_date):
            by_id.pop(rec["tender_id"], None)
            continue
        if not rec["tender_id"]:
            continue
        if rec["tender_id"] in by_id:
            previous = by_id[rec["tender_id"]]
            if (rec["nit_id"] and previous.get("nit_id") == rec["nit_id"]
                    and rec["bid_submission_end_date"] == previous["bid_submission_end_date"]):
                for key in ("criteria_at", "attempt_at", "checklist_count", "emd_inr", "tender_fee_inr", "eligibility"):
                    if key in previous and key not in raw:
                        rec[key] = previous[key]
            rec["first_seen_at"] = previous.get("first_seen_at", now_iso)
            rec["published_date"] = rec["published_date"] or previous.get("published_date", "")
        by_id[rec["tender_id"]] = rec

    return sorted(newest_per_track(by_id.values()), key=lambda r: (r["bid_submission_end_date"] or "9999-12-31", r["tender_id"]))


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
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Output JSON store path.")
    args = parser.parse_args()

    store = load_store(args.output)
    incoming: list[dict] = []
    source_mode = store.get("source_mode", "sample")

    if args.input:
        incoming = json.loads(args.input.read_text(encoding="utf-8"))
        source_mode = "file"
    elif args.live and not args.prune_only:
        incoming, store["feeds"] = fetch_live()
        if source_mode == "sample":
            store["tenders"] = []
        source_mode = "live"

    now_iso = datetime.now(IST).isoformat(timespec="seconds")
    ref_date = today_ist()
    before_count = len(store.get("tenders", []))
    updated = merge_and_prune(store.get("tenders", []), incoming, ref_date, now_iso)

    if args.live and not args.prune_only and not args.input and store["feeds"]["Services"] != "unavailable":
        enrich(updated, now_iso)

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
