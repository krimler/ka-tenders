"""Unit tests for operations-only filtering, expiry pruning, and cascade doc deletion."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from extract_docs import prune_orphan_docs, write_tender_docs  # noqa: E402
from filter_tenders import classify_tender  # noqa: E402
from sync_tenders import merge_and_prune  # noqa: E402


class TestOperationsFilter(unittest.TestCase):
    def test_includes_canteen_cafe_hotel_and_mess_operations(self) -> None:
        cases = [
            ({"category": "SERVICES", "title": "Running and management of Hospital Canteen at District Hospital Mysuru"}, "Canteen"),
            ({"category": "AUCTION", "title": "Leasing of Café and Refreshment Stall at Kempegowda Bus Station"}, "Café / Stall"),
            ({"category": "SERVICES", "title": "Operation and Maintenance of KSTDC Tourist Hotel and Guest House, Hampi"}, "Hotel / Guest House"),
            ({"category": "SERVICES", "title": "Outsourcing of Hostel Mess and Catering Services for Engineering College"}, "Mess / Catering"),
            ({"category": "SERVICES", "title": "Design and Development of Generative AI Citizen Helpdesk and e-Governance Portal"}, "Software & AI Build"),
            ({"category": "SERVICES", "title": "AI Consulting and Digital Transformation Advisory Services for State Department"}, "AI & IT Consulting"),
            ({"category": "SERVICES", "title": "CERT-In Application Security Audit, VAPT and AI Security Red-Teaming"}, "Software & AI Security"),
        ]
        for tender, expected in cases:
            with self.subTest(title=tender["title"]):
                self.assertEqual(classify_tender(tender), expected)

    def test_excludes_goods_supplies_and_civil_works(self) -> None:
        rejected = [
            {"category": "GOODS", "title": "Supply of stainless steel utensils for Government Canteen"},
            {"category": "SERVICES", "title": "Purchase of kitchen equipment and refrigerators for Hospital Canteen"},
            {"category": "SERVICES", "title": "Supply of groceries and raw provisions to Hostel Mess"},
            {"category": "WORKS", "title": "Construction and roofing repair of Canteen Shed"},
            {"category": "SERVICES", "title": "Repair of canteen furniture and chimney"},
            {"category": "GOODS", "title": "Supply of 50 laptops, desktops and printers for AI Lab"},
            {"category": "SERVICES", "title": "Purchase of CCTV cameras, UPS and network switches for IT Cell"},
            {"category": "SERVICES", "title": "Structured cabling, Wi-Fi and LAN networking installation for District Office"},
            {"category": "SERVICES", "title": "AMC of servers, racks and networking hardware for e-Governance Cell"},
            {"category": "SERVICES", "title": "Security guard outsourcing for District Collectorate"},
        ]
        for tender in rejected:
            with self.subTest(title=tender["title"]):
                self.assertIsNone(classify_tender(tender))


class TestUpsertAndPrune(unittest.TestCase):
    def test_prunes_expired_and_upserts_active(self) -> None:
        existing = [
            {
                "tender_id": "OLD-001",
                "title": "Running Canteen at Old Office",
                "category": "SERVICES",
                "facility_type": "Canteen",
                "bid_submission_end_date": "2026-12-20",
                "first_seen_at": "2026-12-01T06:00:00+05:30",
            },
            {
                "tender_id": "ACT-001",
                "title": "Running Canteen at District Court",
                "category": "SERVICES",
                "facility_type": "Canteen",
                "bid_submission_end_date": "2027-01-10",
                "first_seen_at": "2026-12-10T06:00:00+05:30",
            },
        ]
        incoming = [
            {
                "tender_id": "ACT-001",
                "title": "Running Canteen at District Court (Corrigendum)",
                "category": "SERVICES",
                "bid_submission_end_date": "2027-01-15",
            },
            {
                "tender_id": "NEW-002",
                "title": "Leasing of Tea Stall and Cafe at Bus Stand",
                "category": "AUCTION",
                "bid_submission_end_date": "2027-01-05",
            },
            {
                "tender_id": "NOISE-003",
                "title": "Purchase of utensils for Canteen",
                "category": "SERVICES",
                "bid_submission_end_date": "2027-01-20",
            },
        ]
        result = merge_and_prune(existing, incoming, ref_date="2026-12-25", now_iso="2026-12-25T18:00:00+05:30")
        ids = [r["tender_id"] for r in result]
        self.assertEqual(ids, ["NEW-002", "ACT-001"])
        act = next(r for r in result if r["tender_id"] == "ACT-001")
        self.assertEqual(act["first_seen_at"], "2026-12-10T06:00:00+05:30")
        self.assertEqual(act["bid_submission_end_date"], "2027-01-15")

    def test_cascade_deletes_expired_tender_doc_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            docs_dir = Path(tmp) / "docs"
            write_tender_docs(docs_dir, "ACT-001", [{"name": "nit.pdf", "extracted_text": "active"}])
            write_tender_docs(docs_dir, "OLD-001", [{"name": "old.pdf", "extracted_text": "expired"}])

            removed = prune_orphan_docs({"ACT-001"}, docs_dir)
            self.assertEqual(removed, ["OLD-001.json"])
            self.assertTrue((docs_dir / "ACT-001.json").exists())
            self.assertFalse((docs_dir / "OLD-001.json").exists())


if __name__ == "__main__":
    unittest.main()
