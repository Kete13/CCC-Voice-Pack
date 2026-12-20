"""Convert an .xlsx export of the CCC voice lines sheet into manifest/lines.csv (the 'Lines' sheet).

Columns are matched by header name, so columns can be moved or added in the sheet.
"""
import csv, sys, openpyxl

COLUMNS = ["Captain", "Ship chain", "Event", "Line (exact, from CCC)", "Spoken text (with tags)",
           "Status", "Notes", "Voice", "Speed", "Line ID"]

wb = openpyxl.load_workbook(sys.argv[1], read_only=True, data_only=True)
ws = wb["Lines"]
rows = [[("" if v is None else (f"{v:.2f}" if isinstance(v, float) else str(v))) for v in r] for r in ws.iter_rows(values_only=True)]
while rows and not any(rows[-1]): rows.pop()
header = rows[0]
idx = {name: header.index(name) for name in COLUMNS if name in header}
missing = [c for c in COLUMNS if c not in idx and c != "Ship chain"]
assert not missing, f"sheet is missing columns: {missing}"
out = [[c for c in COLUMNS if c in idx]] + [[r[idx[c]] if idx[c] < len(r) else "" for c in COLUMNS if c in idx] for r in rows[1:]]
with open(sys.argv[2], "w", newline="", encoding="utf-8") as f:
    csv.writer(f).writerows(out)
print(len(out) - 1, "lines")
