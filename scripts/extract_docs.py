"""Extract text from attached tender documents and cascade-prune orphan doc files (ADR-0004)."""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

SAFE_ID_RE = re.compile(r"[^A-Za-z0-9._-]+")


def safe_doc_stem(tender_id: str) -> str:
    """Convert a tender ID into a filesystem-safe filename stem."""
    return SAFE_ID_RE.sub("_", tender_id.strip()).strip("_") or "unknown"


def extract_text_from_file(path: Path) -> str:
    """Extract plain text from a local PDF, DOCX, or text file."""
    suffix = path.suffix.lower()
    if suffix == ".docx":
        with zipfile.ZipFile(path) as zf:
            xml_bytes = zf.read("word/document.xml")
        root = ET.fromstring(xml_bytes)
        texts = [el.text for el in root.iter() if el.text]
        return " ".join(texts).strip()
    if suffix == ".pdf":
        try:
            from pypdf import PdfReader  # type: ignore
        except ImportError:
            return "[PDF text extraction requires pypdf — download directly from KPPP]"
        reader = PdfReader(str(path))
        pages = [(page.extract_text() or "").strip() for page in reader.pages]
        joined = "\n\n".join(p for p in pages if p)
        return joined or "[Scanned PDF (no embedded text) — download directly from KPPP]"
    return path.read_text(encoding="utf-8", errors="replace").strip()


def write_tender_docs(docs_dir: Path, tender_id: str, documents: list[dict]) -> Path:
    """Write per-tender extracted document metadata and text to site/data/docs/<id>.json."""
    docs_dir.mkdir(parents=True, exist_ok=True)
    out_path = docs_dir / f"{safe_doc_stem(tender_id)}.json"
    payload = {"tender_id": tender_id, "documents": documents}
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return out_path


def prune_orphan_docs(active_tender_ids: set[str], docs_dir: Path) -> list[str]:
    """Delete any per-tender doc JSON whose tender_id is no longer active."""
    if not docs_dir.exists():
        return []
    keep_stems = {safe_doc_stem(tid) for tid in active_tender_ids}
    removed: list[str] = []
    for doc_file in sorted(docs_dir.glob("*.json")):
        if doc_file.stem not in keep_stems:
            doc_file.unlink()
            removed.append(doc_file.name)
    return removed
