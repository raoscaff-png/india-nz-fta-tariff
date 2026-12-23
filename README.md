# India and New Zealand FTA: tariff commitments, line by line

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25552485.svg)](https://doi.org/10.5281/zenodo.25552485)

Every tariff commitment in the New Zealand and India Free Trade Agreement (in force 20 October 2026), read from the official schedules and put in one table.

- **India's schedule:** 12,453 tariff lines at HS 8 digits (12,918 rows with sub-items), each with its base rate, staging category and what it ends at, and when.
- **New Zealand's schedule:** all 97 HS chapters. Every one is duty free from entry into force.

Compiled by Anil Yadav and RAOSCAFF from the agreement text published by the New Zealand Ministry of Foreign Affairs and Trade.

## What India's schedule says, in one table

| Outcome under the agreement | Tariff lines |
|---|---|
| Duty free on entry into force, 20 October 2026 | 3,736 |
| Duty free from 1 January 2028 (E3) | 704 |
| Duty free from 1 January 2030 (E5) | 981 |
| Duty free from 1 January 2032 (E7) | 2,100 |
| Duty free from 1 January 2035 (E10 and E5 after five years) | 648 |
| Cut to 50% of the base rate (R categories) | 506 |
| Cut to 2.5% on entry into force | 25 |
| Wine, on its own schedule (Annex 2A, paragraph 7) | 13 |
| Tariff rate quota: apples, kiwifruit, albumins, Mānuka honey | 7 |
| Excluded from any commitment | 3,733 |

## Files

| File | What it holds |
|---|---|
| `data/india-schedule.csv` | India's commitments, one row per tariff line or sub-item |
| `data/new-zealand-schedule.csv` | New Zealand's commitments, one row per HS chapter |
| `data-dictionary.md` | Every column, its meaning and allowed values |
| `sources.csv` | The three official PDFs, their URLs, licence and checksums |
| `scripts/download.sh` | Fetches the PDFs from MFAT and checks their checksums |
| `scripts/build.py` | Rebuilds both CSVs: `uv run --with-requirements requirements.txt scripts/build.py` (needs `pdftotext`) |
| `scripts/validate.py` | Fails on any row that breaks the contract below |
| `scripts/crosscheck.py` | Compares every row with a second, independent reading of the PDF |
| `scripts/prove_checks.py` | Breaks the data on purpose and requires the validator to fail |
| `MUTATION-LOG.txt` | Proof that every check catches the fault it is written for |
| `SAMPLE-20-FOR-RECHECK.csv` | 20 random rows, each linked to its page in the PDF |

## How it is checked

`scripts/validate.py` exits 1 if any of these fail:

- Every one of India's lines 1 to 12,453 is present, once, with contiguous sub-items.
- Every HS code has 8 digits.
- Every staging category is one Annex 2A defines; every unit is one the schedule uses.
- Base rate equals BCD + AIDC + Health Cess + SWS wherever all are numbers (94% of rows; the rest carry specific or compound duties such as "25% or Rs. 600/kg, whichever is higher", kept as written).
- No words sit in a number column, and every compound duty is complete.
- Each staging category carries one outcome and date, and those dates match Annex 2A.
- All 97 New Zealand chapters are present and duty free.
- The source PDFs match the checksums recorded at build time.

Each check was proven by breaking one row and confirming exit 1 (`MUTATION-LOG.txt`).

Every row of India's schedule was also compared, column by column, with a second reading of the PDF by a different tool (`scripts/crosscheck.py`). They agree on all but 7 rows, where the second reading puts wrapped words in the wrong column. Those 7 were checked by eye, are listed in the script, and hold the same words in both readings. That comparison is what found the errors corrected in version 1.1 (`CHANGELOG.md`).

## Limits

- This is the agreement's schedule, not India's applied tariff. Customs rates change by notification; check the current applied rate before a shipment.
- Goods must meet the agreement's rules of origin to get these rates.
- Dates are derived from Annex 2A's staging rules (year 1 runs from 20 October 2026 to 31 December 2026). Intermediate yearly rates are not listed.
- Tariff rate quota volumes and the wine schedule are in Annex 2A and are not tabulated here.

## How to cite

Yadav, Anil and RAOSCAFF (2026). *India and New Zealand FTA: tariff commitments, line by line*, version 1.1. RAOSCAFF. https://doi.org/10.5281/zenodo.25552485

See `CITATION.cff`.

## Licence

The compilation is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): reuse it freely, credit Anil Yadav and RAOSCAFF, and link to https://raoscaff.com/trade/india-new-zealand?src=gh-data-india-nz-fta-tariff.

The source schedules are Crown copyright, licensed by MFAT under CC BY 4.0. Attribute them to the Crown, as the Ministry's copyright page asks.

More on this corridor: [India and New Zealand Corridor Brief](https://raoscaff.com/trade/india-new-zealand?src=gh-data-india-nz-fta-tariff) · [New Zealand and UAE CEPA tariff dataset](https://github.com/raoscaff-png/nz-uae-cepa-tariff) · [RAOSCAFF](https://raoscaff.com?src=gh-data-india-nz-fta-tariff)
