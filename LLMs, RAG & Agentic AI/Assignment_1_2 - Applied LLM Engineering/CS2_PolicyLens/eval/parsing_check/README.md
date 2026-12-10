# manual parsing check: 10 random pages (seed 7, pipeline v1.2)

each page: the rendered page (`NN_<doc>_p<page>.png`) next to what the pipeline extracted after cleaning (`.txt`, `[TABLE]` / `[HEADING]` marked). read side by side, by hand.

| # | document | page | method | cols | tables | chars | what the check found |
|---|---|---|---|---|---|---|---|
| 1 | dpdp_rules_2025 | 12 | native | 1 | 0 | 0 | page is Hindi only (Hindi text of rule 23 + First Schedule). running head + page number removed, every Hindi block kept out → nothing indexed. correct: the English text of the same rules is later in the PDF |
| 2 | dpdp_rules_2025 | 37 | native | 1 | 2 | 2821 | both Fourth Schedule tables come out as markdown with every row intact. flaw: Part B's header row ("S. No. Purposes Conditions") also appears once as loose text above the table |
| 3 | muthoot_auction_policy_2026 | 8 | native | 1 | 0 | 2693 | refund procedure steps in order, "Review of Auction Policy" detected as a heading, nothing missing |
| 4 | pml_rules_2005_consolidated | 18 | native | 1 | 0 | 2875 | rule 9 risk-assessment clauses (a)–(d) each on their own line, bracketed amendment text kept, order correct |
| 5 | rbi_nbfc_capital_adequacy_2025 | 22 | native | 1 | 1 | 2128 | risk-weight table matches the page row for row, values included ((e)(i) consumer credit → 125, (e)(ii) cards → 125, ...); the "Provided further" row carried over from p21 stays one merged cell |
| 6 | rbi_nbfc_credit_facilities_2025 | 7 | native | 1 | 0 | 2099 | definitions (ii)–(v) in order. small artifact: a line-break hyphen before a capital stays as "Non- Banking" (only lower-case continuations are re-joined) |
| 7 | rbi_nbfc_credit_facilities_2025 | 37 | native | 1 | 0 | 1815 | paragraphs 58–60 complete, "C. Flexibility of repayment periodicity" detected as a heading |
| 8 | rbi_nbfc_internal_ombudsman_2026 | 15 | native | 1 | 0 | 95 | the page really holds one carried-over sentence; page number removed, the superscript in "15th" joins correctly |
| 9 | rbi_nbfc_kyc_2025 | 19 | native | 1 | 0 | 1918 | "Chapter III – Customer Acceptance Policy" heading + items (1)–(10) in order, nothing lost |
| 10 | rbi_nbfc_kyc_2025 | 89 | native | 1 | 0 | 2550 | UAPA freezing-procedure paragraphs complete and in order |

**result**: 10/10 pages have no lost or reordered body text. 2 small defects (a duplicated table header line, "Non- Banking"), 1 page correctly left out (Hindi twin).

none of the 10 random pages happened to be scanned or two-column, so those were checked separately: two real scans were hand-transcribed (`../ocr_truth/`, word accuracy in `../ocr_accuracy.md`) and the two-column Bulletin + Gazette pages were read against their images.
