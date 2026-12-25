#!/usr/bin/env python3
"""
rtl_xlsx.py — Make an .xlsx a *properly* right-to-left Hebrew workbook.

A right-aligned sheet is NOT an RTL sheet. RTL in Excel means the whole sheet
flows right-to-left: column A sits on the RIGHT, headers/freeze-panes mirror.
That is a per-worksheet view flag (`sheetView rightToLeft="1"`), not cell
formatting. This script sets it on every sheet and sets RTL reading order on
populated cells so mixed Hebrew/Latin cells read correctly.

Works on any workbook — one you just generated or an existing file to edit.

Usage:
  python rtl_xlsx.py INPUT.xlsx [OUTPUT.xlsx]   # no OUTPUT -> edit in place
Dependency: pip install openpyxl --break-system-packages
"""
import sys
from copy import copy
from openpyxl import load_workbook
from openpyxl.styles import Alignment

def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    inp = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else inp
    wb = load_workbook(inp)
    for ws in wb.worksheets:
        # 1) the essential flag: the whole sheet flows right-to-left
        ws.sheet_view.rightToLeft = True
        # 2) RTL reading order on populated cells (readingOrder=2 == RTL),
        #    preserving any existing alignment settings.
        for row in ws.iter_rows():
            for c in row:
                if c.value is None:
                    continue
                a = c.alignment or Alignment()
                c.alignment = Alignment(
                    horizontal=a.horizontal, vertical=a.vertical,
                    text_rotation=a.text_rotation, wrap_text=a.wrap_text,
                    shrink_to_fit=a.shrink_to_fit, indent=a.indent,
                    readingOrder=2,
                )
    wb.save(out)
    print(f"RTL-enforced workbook: {out}  ({len(wb.worksheets)} sheet(s))")

if __name__ == "__main__":
    main()
