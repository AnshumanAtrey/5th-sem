# index evidence

Qdrant local storage `index/`: 17.93 MB on disk

## `policylens_v1` (structure chunking)

- points: **715** from 35 documents, vectors 768-d, Cosine
- chunk size (cl100k tokens): {'min': 38, 'median': 456, 'max': 801, 'under_300': 6, 'over_800': 2}
- chunks holding a table: 88 · from OCR pages: 23 · flagged superseded: 139
- payload fields: chunk_index, chunk_strategy, doc_id, has_table, ingested_at, is_current, issue_date, issuer, n_tokens, ocr, page_end, page_start, pipeline_version, section_title, source_hash, superseded_by, supersedes, text, text_type, title, url

sample record:

```json
{
  "doc_id": "rbi_nbfc_credit_facilities_2025",
  "title": "Reserve Bank of India (Non-Banking Financial Companies – Credit Facilities) Directions, 2025",
  "url": "https://rbidocs.rbi.org.in/rdocs/notification/PDFs/347MD5CC21D3597C04354B67A42A1A4CB439C.PDF",
  "page_start": 43,
  "page_end": 44,
  "section_title": "A. Salient features of the PCE facility › 84. A clear agreement documenting all aspects of this arrangement shall be signed",
  "issuer": "RBI",
  "issue_date": "2025-11-28",
  "text_type": "text-native",
  "has_table": false,
  "ocr": false,
  "source_hash": "0b5f49f8de6cc832e17de1298fd705764c907b819d9e2db97b4af3b909b5ccb7",
  "supersedes": "rbi_gold_silver_lending_2025",
  "is_current": true,
  "superseded_by": "",
  "ingested_at": "2026-11-03T23:18:18+00:00",
  "pipeline_version": "1.2",
  "chunk_strategy": "structure",
  "chunk_index": 36,
  "n_tokens": 317,
  "text": "84. A clear agreement documenting all aspects of this arrangement shall be signed\n\nbetween the promoter (bond issuer), the PCE providing NBFC, the bondholders\n\n(through the Trustee) and all other lenders to the project. The agreement to thi..."
}
```

## `policylens_v1_fixed` (fixed chunking)

- points: **877** from 35 documents, vectors 768-d, Cosine
- chunk size (cl100k tokens): {'min': 265, 'median': 500, 'max': 643, 'under_300': 6, 'over_800': 0}
- chunks holding a table: 136 · from OCR pages: 28 · flagged superseded: 169
- payload fields: chunk_index, chunk_strategy, doc_id, has_table, ingested_at, is_current, issue_date, issuer, n_tokens, ocr, page_end, page_start, pipeline_version, section_title, source_hash, superseded_by, supersedes, text, text_type, title, url

sample record:

```json
{
  "doc_id": "rbi_md_kyc_2016",
  "title": "Master Direction - Know Your Customer (KYC) Direction, 2016",
  "url": "https://rbidocs.rbi.org.in/rdocs/notification/PDFs/MD18KYCF6E92C82E1E1419D87323E3869BC9F13.PDF",
  "page_start": 54,
  "page_end": 55,
  "section_title": "52. 138Obligations under Weapons of Mass Destruction (WMD) and their",
  "issuer": "RBI",
  "issue_date": "2016-02-25",
  "text_type": "text-native",
  "has_table": false,
  "ocr": false,
  "source_hash": "7ee5c336f273be6970e41f11c57aa9b5eb8ed31c433aeeca0831110e775fdab9",
  "supersedes": "",
  "is_current": false,
  "superseded_by": "rbi_nbfc_kyc_2025",
  "ingested_at": "2026-11-03T23:23:02+00:00",
  "pipeline_version": "1.2",
  "chunk_strategy": "fixed",
  "chunk_index": 65,
  "n_tokens": 500,
  "text": "” laid\n\ndown in terms of section 12A of the WMD Act, 2005 vide Order dated\n\nSeptember 1, 2023, by the Ministry of Finance, Government of India (Annex\n\nIII of this Master Direction).\n\n(b) In accordance with paragraph 3 of the aforementioned ..."
}
```

