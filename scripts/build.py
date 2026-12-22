#!/usr/bin/env python3
"""Build the India and New Zealand FTA tariff dataset from the official schedules.

Source: New Zealand Ministry of Foreign Affairs and Trade, text of the
New Zealand-India Free Trade Agreement (Crown copyright, CC BY 4.0).
Reads the ruled table cells of India's schedule with pdfplumber, pages shared
between workers, and writes data/*.csv.
"""
import csv, hashlib, os, re, sys
from multiprocessing import Pool

import pdfplumber
from text_reading import FIELDS, INDIA_PDF, NZ_PDF, ROOT, SRC, parse_nz, text

OUT = ROOT / "data"
PAGES, WORKERS = 786, min(8, os.cpu_count() or 1)

# Annex 2A, Section B, paragraph 2: what each staging category ends at, and when.
# Year 1 runs from entry into force to 31 December 2026; year N starts 1 January of 2025+N.
ENTRY_INTO_FORCE = "2026-10-20"


def year(n: int) -> str:
    return f"{2025 + n}-01-01"


STAGING_RULES = {
    "EIF": ("duty free", ENTRY_INTO_FORCE, "2(a)"),
    "E3": ("duty free", year(3), "2(b)"),
    "E5": ("duty free", year(5), "2(c)"),
    "E5 (EIF+5)": ("duty free", year(10), "2(d)"),
    "E7": ("duty free", year(7), "2(e)"),
    "E10": ("duty free", year(10), "2(f)"),
    "R0 to 2.5% End Duty": ("2.5%", ENTRY_INTO_FORCE, "2(g)"),
    "R3 to 50% (EIF+5)": ("50% of base rate", year(8), "2(h)"),
    "R5 to 50%": ("50% of base rate", year(5), "2(i)"),
    "R5 to 50% (EIF+5)": ("50% of base rate", year(10), "2(j)"),
    "R10 to 50%": ("50% of base rate", year(10), "2(k)"),
    "Wine": ("reduced as set out in Annex 2A, Section B, paragraph 7", "", "2(l)"),
    "TRQ - Apples": ("tariff rate quota set out in Annex 2A", "", "2(m)"),
    "TRQ - Kiwifruit": ("tariff rate quota set out in Annex 2A", "", "2(m)"),
    "TRQ - Albumins": ("tariff rate quota set out in Annex 2A", "", "2(m)"),
    "TRQ - M\u0101nuka Honey": ("tariff rate quota set out in Annex 2A", "", "2(m)"),
    "EXC": ("excluded from any commitment", "", "2(n)"),
}


CANONICAL = {k.replace(" ", ""): k for k in STAGING_RULES}


def cells(pages):
    out = []
    with pdfplumber.open(INDIA_PDF) as pdf:
        for n in pages:
            for table in pdf.pages[n - 1].extract_tables():
                for i, row in enumerate(table):
                    c = [re.sub(r"\s+", " ", x or "").strip() for x in row]
                    # the 11 printed columns come out as 33 thin ones, three to a column
                    out.append((n, i, [" ".join(x for x in c[j * 3: j * 3 + 3] if x) for j in range(11)]))
    return out


def join(a, b):
    return a + b if a.endswith("/") else (a + " " + b).strip()


def parse_india():
    with Pool(WORKERS) as pool:
        parts = pool.map(cells, [range(1 + i, PAGES + 1, WORKERS) for i in range(WORKERS)])
    rows, page, in_header = [], 0, False
    for n, _, v in sorted((x for part in parts for x in part), key=lambda x: x[:2]):
        if n != page:
            page, in_header = n, True
        if in_header:
            in_header = "(5+6+7+8)" not in v[8]
            continue
        if not any(v):
            continue
        f = dict(zip(["s_no", "hs8", *FIELDS], v))
        if f["aidc"] and f["base_rate"]:  # a line or sub-item with its own rates
            if f["s_no"]:
                f["sub_item"] = 1
            else:
                last = rows[-1]
                f.update(s_no=last["s_no"], hs8=last["hs8"], sub_item=last["sub_item"] + 1, unit=f["unit"] or last["unit"])
            rows.append({**f, "page": n})
        else:  # wrapped text, sometimes from the page before
            for k, t in f.items():
                if t:
                    rows[-1][k] = join(rows[-1][k], t)
    for r in rows:
        r["hs8"] = r["hs8"].replace("ex- ", "ex-")
        r["unit"] = r["unit"].replace("/ ", "/").replace("GRMFissile", "GRM Fissile").replace("K G", "KG")
        # narrow cells break inside a value ("E I F"), so match the category without its spacing
        r["staging_category"] = CANONICAL[re.sub(r"\s", "", r["staging_category"]).replace("\u2013", "-")]
        r["end_treatment"], r["end_date"], r["annex_2a_para"] = STAGING_RULES[r["staging_category"]]
        r["source_doc"] = INDIA_PDF.name
    return rows


def main() -> int:
    OUT.mkdir(exist_ok=True)
    india, nz = parse_india(), parse_nz(text(NZ_PDF))
    with open(OUT / "india-schedule.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["s_no", "sub_item", "hs8", *FIELDS, "end_treatment", "end_date",
                                           "annex_2a_para", "source_doc", "page"])
        w.writeheader()
        w.writerows(india)
    with open(OUT / "new-zealand-schedule.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["hs_chapter", "description", "staging_category", "end_treatment",
                                           "end_date", "source_doc"])
        w.writeheader()
        w.writerows({**r, "end_treatment": "duty free", "end_date": ENTRY_INTO_FORCE, "source_doc": NZ_PDF.name} for r in nz)
    with open(OUT / "source-files.sha256", "w") as fh:
        for p in sorted(SRC.glob("*.pdf")):
            fh.write(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  source/{p.name}\n")
    print(f"india rows {len(india)}; new zealand chapters {len(nz)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
