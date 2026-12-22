# Data dictionary

## data/india-schedule.csv

| Column | Meaning |
|---|---|
| `s_no` | Line number in Appendix 2A-1, 1 to 12,453 |
| `sub_item` | 1 for the line itself; 2 and up for unnumbered sub-items that carry their own rates under the same HS code |
| `hs8` | HS code at 8 digits, as of 1 May 2025. `ex-` marks part of a line (for example `ex-04090000`, Mānuka honey) |
| `description` | Description as printed |
| `unit` | One of: KG, Pieces/Items, Square Metre, Cubic Meter, Metres, Pairs, Litres, Metric Ton, Carat, Thousands of Pieces/Items, 1000 KWh, GRM Fissile Isotope |
| `bcd` | Basic Customs Duty, in % unless written otherwise |
| `aidc` | Agriculture Infrastructure and Development Cess, % |
| `health_cess` | Health Cess, % |
| `sws` | Social Welfare Surcharge, in % unless written otherwise |
| `base_rate` | The base rate the commitment starts from: BCD + AIDC + Health Cess + SWS |
| `staging_category` | Category defined in Annex 2A, Section B, paragraph 2 |
| `remarks` | Remarks as printed (for example "Only sheep") |
| `end_treatment` | What the category ends at: duty free, 50% of base rate, 2.5%, a tariff rate quota, the wine schedule, or excluded |
| `end_date` | When it reaches that, ISO date. Empty for TRQ, wine and excluded lines |
| `annex_2a_para` | Paragraph of Annex 2A, Section B that sets the rule |
| `source_doc` | Source PDF file name |
| `page` | Page of the source PDF |

## data/new-zealand-schedule.csv

| Column | Meaning |
|---|---|
| `hs_chapter` | HS chapter, 01 to 97 |
| `description` | Chapter description as printed |
| `staging_category` | Always EIF |
| `end_treatment` | duty free |
| `end_date` | 2026-10-20 |
| `source_doc` | Source PDF file name |
