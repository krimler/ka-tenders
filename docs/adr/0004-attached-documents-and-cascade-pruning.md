# 0004: Attached Tender Documents and Cascade Pruning

- **Status:** Accepted
- **Date:** 2026-12-25

## Context

Core bidding details for Karnataka hospitality tenders (menu rate cards, security deposit, electricity/water sub-meter terms, FSSAI/EPF/ESIC clauses, and corrigenda) live inside attached NIT, Tender Document, BoQ, and Corrigendum files on KPPP. Committing raw 20–70 MB PDFs/DOCX files would bloat the Git repository, yet operators need to see what documents exist and query their contents without manually downloading every file.

## Decision

1. **Per-Tender Extracted Doc Store:** For each active tender, store attachment metadata (`name`, `doc_type`, `size_kb`, `download_url`) and extracted plain text in `site/data/docs/<safe_tender_id>.json`. Raw downloaded PDFs/DOCX/XLSX files are processed in `tmp/` and deleted immediately after extraction.
2. **Mandatory Cascade Deletion:** Every run of `scripts/sync_tenders.py` calls `prune_orphan_docs(active_ids, docs_dir)` to delete any `site/data/docs/*.json` file whose tender is no longer active (expired or removed). GitHub Actions stages `site/data/` with `git add -A` so deletions are committed automatically.
3. **Portal UI:** The detail pane displays an **Attached Documents** list with document type badges, sizes, direct KPPP download links, and an inline **Search inside attached documents** box that highlights matching snippets across all attached files for that tender.

## Consequences

- **Positive:** Operators can inspect attachments and query NIT clauses directly in the browser while keeping the Git repository tiny and free of orphaned files.
- **Trade-offs / Risks:** Scanned image-only PDFs require OCR to extract text; initial extractor handles text-based PDFs (`pypdf` when installed) and DOCX (stdlib XML), flagging scanned PDFs as `"OCR required — download from KPPP"`.
