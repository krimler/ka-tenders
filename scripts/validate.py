"""Check the production index before publishing it."""
from datetime import date
from filter_tenders import TRACK_BY_TYPE, classify_tender
from sync_tenders import DEFAULT_OUTPUT, TRACK_LIMIT, load_store, today_ist


def validate(store):
    rows = store["tenders"]
    assert store["source_mode"] == "live"
    assert store["active_count"] == len(rows) == len({r["tender_id"] for r in rows})
    counts = dict.fromkeys(TRACK_BY_TYPE.values(), 0)
    for row in rows:
        assert row["tender_id"] and row["title"]
        assert row["category"] in ("SERVICES", "AUCTION")
        assert row["facility_type"] in TRACK_BY_TYPE
        assert classify_tender(dict(row, scope=row["nit_highlights"])) == row["facility_type"]
        assert date.fromisoformat(row["bid_submission_end_date"]) >= date.fromisoformat(today_ist())
        assert isinstance(row["attachments"], list) and isinstance(row["eligibility"], list)
        counts[TRACK_BY_TYPE[row["facility_type"]]] += 1
    assert max(counts.values()) <= TRACK_LIMIT
    print(f"Validated active listings {counts}")


if __name__ == "__main__":
    validate(load_store(DEFAULT_OUTPUT))
