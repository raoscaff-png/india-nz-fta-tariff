# Changelog

## 1.1 (2026-12-22)

Corrects 7 of 12,918 rows where wrapped text had been read into the wrong column. If you downloaded version 1.0, replace it.

- **Line 3597 (HS 30042099):** the staging category is R5 to 50% (EIF+5), so the duty reaches 50% of the base rate on 1 January 2035. Version 1.0 said 1 January 2030.
- **Lines 6368, 6375, 6781, 7443 and 7691:** compound duties now carry their full wording, and AIDC and SWS hold only their own values.
- **Line 9763 (HS 84013000):** the unit is GRM Fissile Isotope, and the description and duty no longer carry parts of it.
- The build now reads the PDF's ruled table cells. The earlier text reading is kept as an independent cross-check of every row.
- The validator now rejects words in number columns, incomplete compound duties and split staging categories.

## 1.0 (2026-12-22)

- First release. India: 12,453 lines, 12,918 rows. New Zealand: 97 chapters.
- Built from the MFAT schedules retrieved 2026-12-22 (checksums in `sources.csv`).
