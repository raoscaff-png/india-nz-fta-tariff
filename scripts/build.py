#!/usr/bin/env python3
"""Build the India-New Zealand FTA tariff dataset from the official schedules.

Source: New Zealand Ministry of Foreign Affairs and Trade, text of the
New Zealand-India Free Trade Agreement (Crown copyright, CC BY 4.0).
Reads source/*.pdf with pdftotext -layout and writes data/*.csv. Run
scripts/download.sh first if source/ is empty.
"""
import csv, hashlib, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "source"
OUT = ROOT / "data"
INDIA_PDF = SRC / "7.-Appendix-2A-1-Schedule-of-Tariff-Committments-of-India.pdf"
NZ_PDF = SRC / "8.-Appendix-2A-2-Schedule-of-Tariff-Committments-of-New-Zealand.pdf"

ROW = re.compile(r"^\s*(\d{1,5})\s+(ex-|\d{8})\s{2,}")
FOOTER = re.compile(r"^\s*2A-[12] - (\d+)\s*$")
HEADER = re.compile(r"^\s+HS\s{2,}")
# Closed vocabularies. Staging names are those Annex 2A, Section B, paragraph 2
# defines; units are the ones the schedule itself uses.
STAGING_NAMES = ["EIF", "E3", "E5", "E5 (EIF+5)", "E7", "E10", "R0 to 2.5% End Duty", "R3 to 50% (EIF+5)",
                 "R5 to 50%", "R5 to 50% (EIF+5)", "R10 to 50%", "Wine", "TRQ - Apples", "TRQ - Kiwifruit",
                 "TRQ - Albumins", "TRQ - Mānuka Honey", "EXC"]
UNIT_NAMES = ["KG", "Pieces/Items", "Square Metre", "Cubic Meter", "Metres", "Pairs", "Litres", "Metric Ton",
              "Carat", "Thousands of Pieces/Items", "1000 KWh", "GRM"]
CLOSED = {"unit": UNIT_NAMES, "staging_category": STAGING_NAMES}


def join(a, b):
    """Join wrapped text; a word broken after a slash rejoins without a space."""
    return (a + b) if a.endswith("/") else (a + " " + b).strip()


def fits(field, text):
    """True if text is, or begins, an allowed value of a closed field."""
    return field not in CLOSED or any(v.startswith(text) for v in CLOSED[field])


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

FIELDS = ["description", "unit", "bcd", "aidc", "health_cess", "sws", "base_rate", "staging_category", "remarks"]


def text(pdf: Path) -> list[str]:
    return subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True, check=True).stdout.split("\n")


def chunks(line: str, start: int = 0):
    """(position, text) for each run of text separated by 2+ spaces."""
    for m in re.finditer(r"\S+(?: \S+)*", line[start:]):
        yield start + m.start(), m.group(0)


STAGING = re.compile(r"^(EIF|EXC|E3|E5|E5 \(EIF\+5\)|E7|E10|R0 to 2\.5%|R3 to 50%|R5 to 50%|R10 to 50%|Wine|TRQ -)$")


def split_rated(ch):
    """Assign (position, text) chunks of a rated line to fields, reading from the right.

    Returns (fields, spans) or None. The staging category is the last chunk that
    matches STAGING; the five rate columns and the unit sit immediately left of it;
    everything further left is the description; anything right of it is remarks.
    """
    idx = max((i for i, (_, t) in enumerate(ch) if STAGING.match(t)), default=None)
    if idx is None or idx < 6:
        return None
    f, spans = {k: "" for k in FIELDS}, {}
    for k, (pos, t) in zip(["unit", "bcd", "aidc", "health_cess", "sws", "base_rate", "staging_category"], ch[idx - 6: idx + 1]):
        f[k], spans[k] = t, pos
    if idx >= 7:
        f["description"], spans["description"] = " ".join(t for _, t in ch[: idx - 6]), ch[0][0]
    glued = next((u for u in UNIT_NAMES if f["unit"].startswith(u) and f["unit"][len(u):len(u) + 1].isupper()), None)
    if glued:
        # the PDF ran the unit into the next column's word (e.g. "GRMFissile")
        f["description"] = (f["description"] + " " + f["unit"][len(glued):]).strip()
        f["unit"] = glued
    if not fits("unit", f["unit"]):
        # a sub-item line with no unit of its own: the chunk is description
        f["description"] = (f["description"] + " " + f["unit"]).strip()
        spans.setdefault("description", spans["unit"])
        f["unit"] = ""
    if idx + 1 < len(ch):
        f["remarks"], spans["remarks"] = " ".join(t for _, t in ch[idx + 1:]), ch[idx + 1][0]
    return f, spans


def parse_india(lines: list[str]) -> list[dict]:
    rows, cur, spans, page, in_header = [], None, None, 1, False
    for line in lines:
        ft = FOOTER.match(line)
        if ft:
            # a row's wrapped text can continue on the next page, so the row stays open
            page = int(ft.group(1)) + 1
            continue
        if HEADER.match(line):
            in_header = True
            continue
        if in_header:
            if "(5+6+7+8)" in line:
                in_header = False
            continue
        m = ROW.match(line)
        if m:
            got = split_rated(list(chunks(line, m.end())))
            if got is None:
                raise SystemExit(f"unparsed row line on page {page}: {line.strip()[:90]}")
            f, spans = got
            cur = {"s_no": int(m.group(1)), "sub_item": 1, "hs8": m.group(2), "page": page, **f}
            rows.append(cur)
            continue
        if cur is None or not line.strip():
            continue
        ch = list(chunks(line))
        got = split_rated(ch)
        if got is not None:
            # an unnumbered sub-item under the same tariff line, with its own rates
            f, spans = got
            parent_unit = cur["unit"]
            cur = {"s_no": cur["s_no"], "sub_item": cur["sub_item"] + 1, "hs8": cur["hs8"], "page": page, **f}
            cur["unit"] = cur["unit"] or parent_unit
            rows.append(cur)
            continue
        for p, t in ch:
            if cur["hs8"] == "ex-" and re.fullmatch(r"\d{8}", t):
                cur["hs8"] = "ex-" + t
                continue
            order = sorted(spans, key=lambda key: abs(spans[key] - p))
            if "remarks" not in spans and p > spans["staging_category"] + 8:
                order = ["remarks"] + order
            # closed fields take a wrapped chunk only if it completes a real value
            # a closed field left half-finished (e.g. "Square") claims nearby text that completes it
            # columns shift between pages, so text continued onto a new page gets a wider reach
            reach = 12 if cur["page"] == page else 40
            unfinished = [key for key in order if key in CLOSED and cur[key] and cur[key] not in CLOSED[key]
                          and fits(key, join(cur[key], t)) and abs(spans[key] - p) <= reach]
            k = unfinished[0] if unfinished else next(key for key in order if fits(key, join(cur[key], t)))
            cur[k] = join(cur[k], t)
    for r in rows:
        for k in FIELDS:
            r[k] = re.sub(r"\s+", " ", r[k]).strip()
    return rows


def parse_nz(lines: list[str]) -> list[dict]:
    rows, cur = [], None
    for line in lines:
        m = re.match(r"^\s{2,}(\d{2})\s{2,}(.+?)\s{2,}(EIF)\s*$", line)
        if m:
            cur = {"hs_chapter": m.group(1), "description": m.group(2).strip(), "staging_category": m.group(3)}
            rows.append(cur)
            continue
        if cur and line.strip() and not FOOTER.match(line) and not line.strip().startswith(("HS Chapter", "APPENDIX", "SCHEDULE")):
            cur["description"] = re.sub(r"\s+", " ", cur["description"] + " " + line.strip())
        if FOOTER.match(line):
            cur = None
    return rows


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    OUT.mkdir(exist_ok=True)
    india = parse_india(text(INDIA_PDF))
    for r in india:
        end, when, para = STAGING_RULES[r["staging_category"]]
        r["end_treatment"], r["end_date"], r["annex_2a_para"] = end, when, para
        r["source_doc"] = INDIA_PDF.name
    with open(OUT / "india-schedule.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["s_no", "sub_item", "hs8", *FIELDS, "end_treatment", "end_date",
                                           "annex_2a_para", "source_doc", "page"])
        w.writeheader()
        w.writerows(india)
    nz = parse_nz(text(NZ_PDF))
    with open(OUT / "new-zealand-schedule.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["hs_chapter", "description", "staging_category", "end_treatment",
                                           "end_date", "source_doc"])
        w.writeheader()
        for r in nz:
            r.update(end_treatment="duty free", end_date=ENTRY_INTO_FORCE, source_doc=NZ_PDF.name)
        w.writerows(nz)
    with open(OUT / "source-files.sha256", "w") as fh:
        for p in sorted(SRC.glob("*.pdf")):
            fh.write(f"{sha(p)}  source/{p.name}\n")
    print(f"india rows {len(india)}; new zealand chapters {len(nz)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
