# SOP-10: Indian GST Zero-Rating (LUT vs IGST), Export Valuation & Compliance Penalties
**Issuing Authority:** Lakshmi Textile Export Compliance Helpdesk  
**Effective Date:** April 1, 2026 | **Document ID:** DOC-10  

## 1. GST Zero-Rated Export Options for Garment Exporters
Under Section 16 of the IGST Act, 2017, physical export of garments from India is a **zero-rated supply**. Exporters may choose between two legal routes:
- **Option 1 — Export under LUT (Letter of Undertaking, Form GST RFD-11):** Exporter ships goods **without paying IGST** at the time of export and subsequently claims a refund of accumulated Input Tax Credit (ITC) on fabric, yarn, trims, and job-work services by filing **Form GST RFD-01** on the GST portal within **2 years** from the relevant date (date of vessel/aircraft departure). An LUT must be renewed annually **before April 1** of each financial year. This option is strongly recommended for SME exporters to preserve working capital.
- **Option 2 — Export with Payment of IGST:** Exporter pays IGST on the export invoice (using available ITC or cash) and receives an **automatic IGST refund** credited to the AD Bank account once the Shipping Bill matches **GSTR-1 (Table 6A)**, **GSTR-3B** is filed, and an error-free EGM is transmitted on ICEGATE. Note: Exporters operating under Advance Authorisation or EOU/EPCG must verify **Rule 96(10)** restrictions/amendments before opting for the IGST-payment route to avoid refund scrolls being blocked.

## 2. Common ICEGATE IGST Refund Error Codes & Resolution
- **`SB000`:** Successfully validated — refund queued for PFMS disbursement.
- **`SB003` (GSTIN Mismatch):** Exporter GSTIN on the Shipping Bill does not match GSTR-1; resolved by amending GSTR-1 Table 9A.
- **`SB005` (Invalid Invoice Number):** Invoice number or invoice date in the Shipping Bill differs from GSTR-1 (even by a hyphen or leading zero); resolved via ICEGATE Officer Interface concordance table for minor clerical mismatches or GSTR-1 amendment.
- **`SB006` (Gateway EGM Not Available):** Shipping line has not filed the Gateway EGM; exporter must follow up with the CHA/carrier to file and clear EGM errors before refund unlocks.

## 3. Customs Valuation & Over-Invoicing Red Flags
Under Section 14 of the Customs Act, 1962 and Customs Valuation (Determination of Value of Export Goods) Rules, 2007:
- Export value must reflect the bona fide **Transaction Value (FOB)** at the time and place of exportation.
- **Over-invoicing to inflate Duty Drawback or RoDTEP claims** is a serious offense under Section 114 and Section 114AA of the Customs Act, carrying monetary penalties of **up to 5 times the value of goods** (Section 114AA for false/incorrect declarations), seizure/confiscation of cargo, suspension of IEC, and criminal prosecution under the Customs Act.
- **PMV (Present Market Value) Verification:** Customs RMS automatically flags export consignments whose declared FOB exceeds **150% of domestic PMV** for physical examination and market inquiry; drawback is legally capped when drawback exceeds one-third of the market price of the export goods (Section 76(1)(b)).

## 4. Mandatory Annual Compliance Calendar for Garment Exporters
- **Before March 31 / April 1:** Renew GST LUT (Form RFD-11) for the upcoming financial year; renew AEPC RCMC (Registration-Cum-Membership Certificate) if expired.
- **April 1 – June 30 (Annual IEC Update):** Under DGFT Foreign Trade Policy, every IEC holder MUST confirm/update their **IEC profile online on the DGFT portal between April and June every year** — even if no details changed. Failure to update by **June 30** results in **automatic IEC deactivation**, halting all Shipping Bill filings on ICEGATE until reactivated.
- **Monthly / Quarterly:** Reconcile EDPMS (RBI export realization tracking) and close open Shipping Bills with e-BRCs within 9 months of shipment date.
