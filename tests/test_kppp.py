"""Offline checks for public search responses."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import kppp

SERVICE = dict(id=1, category="SERVICES", status="PUBLISHED", tenderNumber="KA/1",
               title="Software development", publishedDate="20-12-2026 10:00:00",
               tenderClosureDate="02-01-2027 12:00:00")


class TestImport(unittest.TestCase):
    @patch("kppp.request", side_effect=[([SERVICE], 2), ([dict(SERVICE, id=2)], 2)])
    def test_pages_and_dates(self, request):
        rows = list(kppp.pages(False))
        self.assertEqual(len(rows), 2)
        self.assertEqual(request.call_args_list[0].args[1]["status"], "PUBLISHED")
        self.assertIn("page=1", request.call_args.args[0])
        self.assertEqual(kppp.listing(rows[0], False)["bid_submission_end_date"], "2027-01-02")

    @patch("kppp.request")
    def test_independent_auction_deadline(self, request):
        auction = dict(auctionNoticeId=42, auctionNoticeNumber="KA/2",
                       auctionPublishedDate="18-12-2026", auctionTitle="Lease of café")
        schedule = {"auctionParticipationInterestDate": "01-01-2027 10:00:00"}
        request.side_effect = [TimeoutError(), ([auction], 1),
                               ({"auctionScheduleInformationDTO": {"auctionSchedule": schedule}}, -1)]
        rows, feeds = kppp.fetch_live()
        self.assertEqual(feeds, {"Services": "unavailable", "Auctions": "ok"})
        self.assertEqual(rows[0]["bid_submission_end_date"], "2027-01-01")
