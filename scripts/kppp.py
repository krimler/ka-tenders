"""Public KPPP listings only. No login, cookies or automated security checks."""
import json
import re
import time
import urllib.request
from datetime import datetime
from http.client import HTTPException

from filter_tenders import classify_tender

KPPP_HOST = "https://kppp.karnataka.gov.in"
API = KPPP_HOST + "/supplier-registration-service/v1/api/portal-service/"
ERRORS = (OSError, HTTPException, ValueError, TypeError, KeyError, AttributeError)


def request(path, payload=None, *, attempts=3, timeout=25):
    time.sleep(1)
    req = urllib.request.Request(API + path, data=json.dumps(payload).encode() if payload else None,
                                 headers={"Content-Type": "application/json", "Accept": "application/json",
                                          "Origin": KPPP_HOST, "Referer": KPPP_HOST + "/"})
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                return json.load(response), int(response.headers.get("X-Total-Count", -1))
        except (OSError, HTTPException) as exc:
            if attempt + 1 == attempts or getattr(exc, "code", 503) not in (502, 503, 504):
                raise
            time.sleep(3 * (attempt + 1))


def pages(auction):
    offset = 0
    first_ids = set()
    for page in range(100):
        if auction:
            path = f"search/auction-search?page={page}&pageSize=500&size=500"
            payload = {"auctionStatus": "PUBLISHED"}
        else:
            path = f"services/search-eproc-tenders?page={page}&size=1500&order-by-tender-publish=true"
            payload = {"category": "SERVICES", "status": "PUBLISHED"}
        rows, total = request(path, payload)
        if not isinstance(rows, list):
            raise ValueError("Unexpected listing response")
        if not rows:
            if offset < total:
                raise ValueError("Incomplete page")
            return
        first = rows[0]["auctionNoticeId" if auction else "id"]
        if first in first_ids:
            raise ValueError("Repeated page")
        first_ids.add(first)
        yield from rows
        offset += len(rows)
        if 0 <= total <= offset:
            return
    raise ValueError("Pagination limit reached")


def iso_date(value):
    return datetime.strptime(value[:10], "%d-%m-%Y").date().isoformat()


def listing(row, auction):
    if auction:
        title = row["auctionTitle"]
        item = dict(category="AUCTION", title=title, tender_id=row["auctionNoticeNumber"])
        if not classify_tender(item) or not re.search(
                r"\b(leas\w*|rent\w*|licen[cs]\w*|operat\w*|running|allot\w*)\b", title, re.I):
            return None
        detail, _ = request(f'{int(row["auctionNoticeId"])}/view-auction')
        schedule = detail["auctionScheduleInformationDTO"]["auctionSchedule"]
        deadline = schedule["auctionParticipationInterestDate"]
        published = row["auctionPublishedDate"]
    else:
        if row["category"] != "SERVICES" or row["status"] != "PUBLISHED":
            return None
        item = dict(category="SERVICES", title=row["title"], tender_id=row["tenderNumber"],
                    nit_id=row.get("nitId"), department=row.get("deptName"), scope=row.get("description") or "",
                    estimated_value_inr=row.get("ecv"))
        if not classify_tender(item):
            return None
        deadline, published = row["tenderClosureDate"], row["publishedDate"]
    item.update(docs_file="", bid_submission_end_date=iso_date(deadline), published_date=iso_date(published))
    return item


def fetch_live():
    items, feeds = [], {}
    for name in ("Services", "Auctions"):
        auction = name == "Auctions"
        count = skipped = 0
        try:
            for row in pages(auction):
                count += 1
                try:
                    item = listing(row, auction)
                    if item:
                        items.append(item)
                except ERRORS as exc:
                    print(f"{name} record skipped: {exc}")
                    skipped += 1
            feeds[name] = "partial" if skipped else "ok"
        except ERRORS as exc:
            print(f"{name} search stopped: {exc}")
            feeds[name] = "partial" if count else "unavailable"
        print(f"{name}: {feeds[name]}, checked {count}, errors {skipped}", flush=True)
    return items, feeds
