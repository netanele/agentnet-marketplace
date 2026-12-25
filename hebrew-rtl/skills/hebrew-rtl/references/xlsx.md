# xlsx — RTL details

The one thing that actually matters: the worksheet **view** flag
`rightToLeft`. It flips the whole grid so column A is on the right and headers
mirror. Right-aligning cells does NOT do this.

`scripts/rtl_xlsx.py` sets it on every sheet (+ RTL cell reading order). Run it
on any workbook after you build/receive it.

## openpyxl, when authoring directly

```python
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

wb = Workbook(); ws = wb.active
ws.sheet_view.rightToLeft = True          # <-- the essential RTL flag (per sheet)

ws["A1"] = "שם";  ws["B1"] = "סכום"
for c in ("A1","B1"):
    ws[c].font = Font(name="David", bold=True)
    ws[c].alignment = Alignment(horizontal="right", readingOrder=2)  # 2 = RTL reading order
```

Notes:
- Set `rightToLeft = True` on **every** worksheet, not just the first.
- `readingOrder=2` on a cell = right-to-left reading; helps mixed Hebrew/Latin cells.
- Numbers, currency (₪), and dates stay LTR within their cell — that is correct;
  don't try to force digits right-to-left.
- Charts: title/legend text in Hebrew renders RTL automatically once the workbook
  font is a Hebrew font; no extra flag needed.
- Freeze panes and column widths work as usual — they mirror with the RTL view.
