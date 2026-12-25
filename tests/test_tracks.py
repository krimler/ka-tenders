import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from filter_tenders import TRACK_BY_TYPE, classify_tender
from sync_tenders import merge_and_prune


class TestTracks(unittest.TestCase):
    def test_primary_service(self):
        cases = {
            "Generative AI training for teachers": "AI Training",
            "Workshop on machine learning": "AI Training",
            "Solid waste management workshop for municipal staff": "Government Workshops",
            "Composite digital crop survey": "Surveys",
            "Street vendor survey and integrated software management system": "Surveys",
            "Supply of AI training equipment": None,
            "Renovation of survey office": None,
            "Manpower for training institute": None,
            "Stall near workshop": None,
        }
        for title, expected in cases.items():
            with self.subTest(title=title):
                self.assertEqual(classify_tender(dict(category="SERVICES", title=title)), expected)
                for category in ["GOODS", "WORKS", "AUCTION"]:
                    self.assertIsNone(classify_tender(dict(category=category, title=title)))

    def test_all_five_limits(self):
        titles = ["Running a canteen", "Software development", "AI training",
                  "Municipal workshop", "Baseline survey"]
        records = [dict(category="SERVICES", title=title, tender_id=f"{n}-{i}",
                        published_date="2026-11-01" if i == 0 else "2026-12-01",
                        bid_submission_end_date="2027-01-01")
                   for n, title in enumerate(titles) for i in range(251)]
        result = merge_and_prune([], records, "2026-12-25", "2026-12-25")
        counts = Counter(TRACK_BY_TYPE[r["facility_type"]] for r in result)
        self.assertEqual(counts, dict.fromkeys(set(TRACK_BY_TYPE.values()), 250))
        self.assertEqual(len(result), 1250)
        self.assertFalse(any(r["tender_id"].endswith("-0") for r in result))
