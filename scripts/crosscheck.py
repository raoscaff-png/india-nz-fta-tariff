#!/usr/bin/env python3
"""Compare every published row with a second, independent reading of the PDF.

build.py reads ruled table cells; text_reading.py reads the page text laid out by
pdftotext. Rows are compared column by column, ignoring spacing. The rows in
KNOWN are ones where the text reading puts wrapped words in the wrong column
(checked by eye against the PDF); for those the whole row's words must still match.
"""
import csv, re, sys
from collections import Counter

from text_reading import FIELDS, INDIA_PDF, ROOT, parse_india, text

KNOWN = {"3597", "6368", "6375", "6781", "7443", "7691", "9763"}
squash = lambda s: re.sub(r"\s", "", s)
letters = lambda r: Counter("".join(squash(r[k]) for k in FIELDS))
built = list(csv.DictReader(open(ROOT / "data/india-schedule.csv", encoding="utf-8")))
read = parse_india(text(INDIA_PDF))
bad = abs(len(built) - len(read))
used = set()
for b, r in zip(built, read):
    diff = [k for k in ("s_no", "sub_item", "hs8", *FIELDS) if squash(b[k]) != squash(str(r[k]))]
    if not diff:
        continue
    if b["s_no"] in KNOWN and letters(b) == letters(r):
        used.add(b["s_no"])
        continue
    bad += 1
    print(f"FAIL s_no {b['s_no']}.{b['sub_item']}: {[(k, b[k], r[k]) for k in diff]}")
print(f"{bad} difference(s) over {len(built)} rows; {len(used)} known text-reading slips, same words in both")
sys.exit(1 if bad else 0)
