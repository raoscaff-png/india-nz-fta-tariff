#!/usr/bin/env python3
"""Prove each validator check: break one thing in a temporary copy, require exit 1."""
import copy, csv, os, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IN, NZ = "data/india-schedule.csv", "data/new-zealand-schedule.csv"
DATA = {f: list(csv.DictReader(open(ROOT / f, encoding="utf-8"))) for f in (IN, NZ)}
cat = lambda rs, c: next(r for r in rs if r["staging_category"] == c)
CASES = [
    ("unchanged", IN, lambda rs: None),
    ("schedule line dropped", IN, lambda rs: rs.pop(500)),
    ("duplicate row", IN, lambda rs: rs.insert(600, rs[600])),
    ("sub-items not contiguous", IN, lambda rs: next(r for r in rs if r["sub_item"] == "2").update(sub_item="9")),
    ("7-digit HS code", IN, lambda rs: rs[300].update(hs8="0101210")),
    ("empty description", IN, lambda rs: rs[700].update(description="")),
    ("unknown unit", IN, lambda rs: rs[400].update(unit="Bags")),
    ("undefined staging category", IN, lambda rs: rs[100].update(staging_category="E4")),
    ("base rate not the sum of its parts", IN, lambda rs: rs[200].update(base_rate="34")),
    ("words leaked into AIDC", IN, lambda rs: rs[250].update(aidc="0 is higher")),
    ("words leaked into SWS", IN, lambda rs: rs[260].update(sws="0 whichever")),
    ("compound duty cut short", IN, lambda rs: rs[270].update(bcd="20.0% or Rs. 83 per piece,")),
    ("half a staging category left in remarks", IN, lambda rs: rs[280].update(remarks="(EIF+5)")),
    ("one category, two outcomes", IN, lambda rs: cat(rs, "E7").update(end_date="2031-01-01")),
    ("a whole category misdated", IN, lambda rs: [r.update(end_date="2030-01-01") for r in rs if r["staging_category"] == "R5 to 50% (EIF+5)"]),
    ("end date out of range", IN, lambda rs: rs[900].update(end_date="2040-01-01")),
    ("page out of range", IN, lambda rs: rs[800].update(page="900")),
    ("missing source_doc", IN, lambda rs: rs[1000].update(source_doc="")),
    ("New Zealand chapter not EIF", NZ, lambda rs: rs[5].update(staging_category="E5")),
    ("New Zealand chapter dropped", NZ, lambda rs: rs.pop(10)),
    ("source PDF altered", None, None),
]


def run(case):
    name, file, fn = case
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        shutil.copytree(ROOT / "data", t / "data")
        (t / "source").mkdir()
        for i, p in enumerate(sorted((ROOT / "source").glob("*.pdf"))):
            if file is None and i == 0:
                (t / "source" / p.name).write_bytes(p.read_bytes() + b"x")
            else:
                os.symlink(p, t / "source" / p.name)
        if fn:
            rs = copy.deepcopy(DATA[file])
            fn(rs)
            with open(t / file, "w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=list(DATA[file][0])); w.writeheader(); w.writerows(rs)
        p = subprocess.run([sys.executable, "-I", str(ROOT / "scripts/validate.py"), str(t)], capture_output=True, text=True)
    first = next((l for l in p.stdout.splitlines() if l.startswith("FAIL")), p.stdout.strip() or p.stderr[-200:])
    return p.returncode == (name != "unchanged") and "Traceback" not in p.stderr, f"{name}: exit {p.returncode} | {first[:170]}"


with ThreadPoolExecutor(6) as ex:
    res = list(ex.map(run, CASES))
print("\n".join(m for _, m in res))
sys.exit(0 if all(ok for ok, _ in res) else 1)
