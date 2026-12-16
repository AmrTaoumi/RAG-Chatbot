Service Name: extraction (port 8005)

Responsibility:
  Converts fetched MARP PDFs into per-page text and document metadata.

Data Owned:
  - `documents` table (`doc_id`, `title`, `url`, `page_count`, `pages`, `extracted_at`)

API Endpoints:
  - [GET] /health - checks Postgres (`503` when down); `consumer` is `connected` or `reconnecting` (still `200`)
  - [GET] /documents - list extracted documents (`[]` when there are none; 503 if the database is unreachable)

Communicates With:
  - ingestion (Events, consumes `DocumentFetched` from queue `extraction.documents`; reads the PDF from the shared `pdfs` volume, read-only)
  - postgres (SQL, writes `documents`; idempotent on `doc_id`)
  - indexing (Events, publishes `DocumentExtracted`)

Known limitations:
  - `page` is the PDF page index, which can differ from the page number printed on the page (covers and contents pages shift it).
  - Text comes from the PDF's text layer only. A scanned PDF with no text is discarded.

Note:
  Extraction was split out of ingestion (Week 2 slide 22 example). Ingestion now only discovers and fetches PDFs.
