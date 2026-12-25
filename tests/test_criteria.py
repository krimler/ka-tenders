import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from criteria import enrich, extract
from sync_tenders import merge_and_prune

ROW = dict(tender_id="KA-1", title="Baseline survey", category="SERVICES", nit_id=42,
           facility_type="Surveys", bid_submission_end_date="2027-01-04")
NOTICE = dict(noticeInvitingTenderDTO=dict(tenderReceiptClose="04-01-2027 17:00:00", emd="1,500"),
              tenderCriterionDocumentList=[dict(documentName="Work order")])


class TestCriteria(unittest.TestCase):
    def test_invalid_deadline_rejected(self):
        with self.assertRaises(ValueError):
            extract(dict(ROW, bid_submission_end_date="2027-01-05"), NOTICE)

    @patch("criteria.request", return_value=(NOTICE, 1))
    def test_cache_for_same_notice_only(self, request):
        cached = ROW.copy()
        enrich([cached], "2026-12-25")
        self.assertEqual(request.call_args.args[0], "42/service-tender-full-view")
        for notice, expected in [(42, 1500), (43, None)]:
            result = merge_and_prune([cached], [dict(ROW, nit_id=notice)], "2026-12-25", "2026-12-25")
            self.assertEqual(result[0]["emd_inr"], expected)

    @patch("criteria.request", side_effect=TimeoutError())
    def test_timeout_does_not_create_a_checklist(self, request):
        row = ROW.copy()
        enrich([row], "2026-12-25")
        self.assertNotIn("criteria_at", row)
