#!/usr/bin/env python3
"""Validate data/*.csv. Exits 1 on any failure, printing each one.

Contract pinned here, not read from the data: the staging categories are the
ones Annex 2A, Section B, paragraph 2 defines, and India's schedule numbers its
lines 1 to 12453 (Appendix 2A-1, as published by MFAT).
"""
import csv, hashlib, re, sys
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
LAST_S_NO = 12453
STAGING = {
    "EIF", "E3", "E5", "E5 (EIF+5)", "E7", "E10",
    "R0 to 2.5% End Duty", "R3 to 50% (EIF+5)", "R5 to 50%", "R5 to 50% (EIF+5)", "R10 to 50%",
    "Wine", "TRQ - Apples", "TRQ - Kiwifruit", "TRQ - Albumins", "TRQ - Mānuka Honey", "EXC",
}
UNITS = {"KG", "Pieces/Items", "Square Metre", "Cubic Meter", "Metres", "Pairs", "Litres", "Metric Ton", "Carat", "Thousands of Pieces/Items", "1000 KWh", "GRM Fissile Isotope"}
NUM = re.compile(r"^\d+(\.\d+)?$")
# "25% or Rs. 600/kg, whichever is higher" or a flat "Rs 35 per kg". "whicheve ris" is the source's own typo.
COMPOUND = re.compile(r"(which ?ever is|whicheve ris) (higher|highest|lower)$|^R[se]\.? ?[\d.]+ [Pp]er (kg|tonne|1000 KWh)$")
fails = []


def fail(msg):
    fails.append(msg)


rows = list(csv.DictReader(open(ROOT / "data/india-schedule.csv", encoding="utf-8")))
seen, by_sno = set(), {}
for r in rows:
    key = (r["s_no"], r["sub_item"])
    where = f"India s_no {r['s_no']}.{r['sub_item']}"
    if key in seen:
        fail(f"{where}: duplicate row")
    seen.add(key)
    by_sno.setdefault(int(r["s_no"]), []).append(int(r["sub_item"]))
    if not re.fullmatch(r"(ex-)?\d{8}", r["hs8"]):
        fail(f"{where}: HS code {r['hs8']!r} is not 8 digits")
    if r["staging_category"] not in STAGING:
        fail(f"{where}: staging category {r['staging_category']!r} is not defined in Annex 2A")
    if r["unit"] not in UNITS:
        fail(f"{where}: unit {r['unit']!r} not recognised")
    if not r["description"]:
        fail(f"{where}: empty description")
    if not (1 <= int(r["page"]) <= 786):
        fail(f"{where}: page {r['page']} outside the 786-page source")
    for k in ("aidc", "health_cess"):
        if not NUM.match(r[k]):
            fail(f"{where}: {k} {r[k]!r} is not a number")
    if not NUM.match(r["sws"]) and r["sws"] not in ("10% of applicable MFN rate", "10 paise per tonne"):
        fail(f"{where}: sws {r['sws']!r} not recognised")
    for k in ("bcd", "base_rate"):
        if not NUM.match(r[k]) and not COMPOUND.search(r[k]):
            fail(f"{where}: {k} {r[k]!r} is neither a number nor a complete compound duty")
    if r["remarks"].startswith("("):
        fail(f"{where}: remark {r['remarks']!r} looks like part of a staging category")
    parts = [r[k] for k in ("bcd", "aidc", "health_cess", "sws")]
    if all(NUM.match(p) for p in parts) and NUM.match(r["base_rate"]):
        if abs(sum(map(float, parts)) - float(r["base_rate"])) > 0.051:
            fail(f"{where}: base rate {r['base_rate']} is not BCD+AIDC+Health Cess+SWS ({'+'.join(parts)})")
    elif not r["base_rate"]:
        fail(f"{where}: empty base rate")

missing = sorted(set(range(1, LAST_S_NO + 1)) - set(by_sno))
if missing:
    fail(f"India: {len(missing)} schedule lines missing, first {missing[:10]}")
extra = sorted(set(by_sno) - set(range(1, LAST_S_NO + 1)))
if extra:
    fail(f"India: unexpected line numbers {extra[:10]}")
for s, subs in by_sno.items():
    if sorted(subs) != list(range(1, len(subs) + 1)):
        fail(f"India s_no {s}: sub-items not contiguous {sorted(subs)}")

nz = list(csv.DictReader(open(ROOT / "data/new-zealand-schedule.csv", encoding="utf-8")))
chapters = [r["hs_chapter"] for r in nz]
expected = [f"{c:02d}" for c in range(1, 98) if c != 77]  # chapter 77 is reserved in the HS
if sorted(chapters) != expected and sorted(chapters) != [f"{c:02d}" for c in range(1, 98)]:
    fail(f"New Zealand: chapters {sorted(set(expected) ^ set(chapters))} differ from HS chapters 01-97")
for r in nz:
    if r["staging_category"] != "EIF":
        fail(f"New Zealand chapter {r['hs_chapter']}: staging {r['staging_category']!r}, expected EIF")

for line in open(ROOT / "data/source-files.sha256"):
    digest, name = line.split()
    p = ROOT / name
    if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != digest:
        fail(f"source file {name} missing or changed since build")

# Annex 2A dates: every dated row falls between entry into force and 1 January of year 10,
# and one staging category always carries one outcome.
pairs = {}
for r in rows:
    pairs.setdefault(r["staging_category"], set()).add((r["end_treatment"], r["end_date"]))
    if r["end_date"] and not ("2026-10-20" <= r["end_date"] <= "2035-01-01"):
        fail(f"India s_no {r['s_no']}.{r['sub_item']}: end date {r['end_date']} outside 2026-10-20 to 2035-01-01")
    if not r["source_doc"]:
        fail(f"India s_no {r['s_no']}.{r['sub_item']}: missing source_doc")
for k, v in pairs.items():
    if len(v) != 1:
        fail(f"India: staging category {k!r} has {len(v)} different outcomes")
OUTCOMES = {
    "EIF": ("duty free", "2026-10-20"), "E3": ("duty free", "2028-01-01"), "E5": ("duty free", "2030-01-01"),
    "E5 (EIF+5)": ("duty free", "2035-01-01"), "E7": ("duty free", "2032-01-01"), "E10": ("duty free", "2035-01-01"),
    "R0 to 2.5% End Duty": ("2.5%", "2026-10-20"), "R3 to 50% (EIF+5)": ("50% of base rate", "2033-01-01"),
    "R5 to 50%": ("50% of base rate", "2030-01-01"), "R5 to 50% (EIF+5)": ("50% of base rate", "2035-01-01"),
    "R10 to 50%": ("50% of base rate", "2035-01-01"), "EXC": ("excluded from any commitment", ""),
}
for k, expect in OUTCOMES.items():
    if k in pairs and pairs[k] != {expect}:
        fail(f"India: {k} should end at {expect}, data says {pairs[k]}")
for r in nz:
    if not r.get("source_doc"):
        fail(f"New Zealand chapter {r['hs_chapter']}: missing source_doc")

for f in fails[:60]:
    print("FAIL", f)
print(f"{len(fails)} failure(s); India rows {len(rows)}, New Zealand chapters {len(nz)}")
sys.exit(1 if fails else 0)
