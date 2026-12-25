"""Enrich only retained listings, rotating through missing public checklists."""
from collections import defaultdict
from itertools import zip_longest
from math import isfinite
from time import monotonic

from filter_tenders import TRACK_BY_TYPE
from kppp import ERRORS, iso_date, request


def amount(value):
    if value is None or not str(value).strip():
        return None
    number = float(str(value).replace(",", ""))
    return number if isfinite(number) and number >= 0 else None


def extract(row, data):
    info = data["noticeInvitingTenderDTO"]
    if iso_date(info["tenderReceiptClose"]) != row["bid_submission_end_date"]:
        raise ValueError("Notice deadline mismatch")
    criteria = []
    for key in ("tenderTechnicalCriterionList", "tenderPreQualCriterionList", "tenderEligibilityCriterionList"):
        for item in data.get(key) or []:
            if item.get("description"):
                criteria.append(item["description"].strip())
    docs = [item["documentName"].strip() for item in data.get("tenderCriterionDocumentList") or []
            if item.get("documentName")]
    return dict(emd_inr=amount(info.get("emd")), tender_fee_inr=amount(info.get("tenderFee")),
                eligibility=list(dict.fromkeys(criteria + docs)), checklist_count=len(docs))


def enrich(rows, now, limit=24):
    groups = defaultdict(list)
    for row in rows:
        if row.get("nit_id"):
            groups[TRACK_BY_TYPE[row["facility_type"]]].append(row)
    for group in groups.values():
        group.sort(key=lambda r: (bool(r.get("criteria_at")), r.get("attempt_at", ""), r["bid_submission_end_date"]))
    queue = [row for batch in zip_longest(*groups.values()) for row in batch if row]
    queue.sort(key=lambda r: bool(r.get("criteria_at")))
    start = monotonic()
    success = 0
    for row in queue[:limit]:
        if monotonic() - start > 100:
            break
        row["attempt_at"] = now
        try:
            data, _ = request(f'{int(row["nit_id"])}/service-tender-full-view', attempts=1, timeout=8)
            row.update(extract(row, data), criteria_at=now)
            success += 1
        except ERRORS as exc:
            if getattr(exc, "code", None) in (401, 403, 429):
                break
    print(f"Updated {success} public checklists")
