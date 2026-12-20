"""Convert an .xlsx export of the CCC voice lines sheet into manifest/lines.csv (the 'Lines' sheet)."""
import csv, sys, openpyxl
wb = openpyxl.load_workbook(sys.argv[1], read_only=True, data_only=True)
ws = wb["Lines"]
rows = [[("" if v is None else (f"{v:.2f}" if isinstance(v, float) else str(v))) for v in r] for r in ws.iter_rows(values_only=True)]
while rows and not any(rows[-1]): rows.pop()
header = rows[0]
assert header[:5] == ["Captain", "Event", "Line (exact, from CCC)", "Spoken text (with tags)", "Status"], header
with open(sys.argv[2], "w", newline="", encoding="utf-8") as f:
    csv.writer(f).writerows([r[:len(header)] for r in rows])
print(len(rows) - 1, "lines")
