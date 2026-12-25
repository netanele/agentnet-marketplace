---
name: hebrew-rtl
description: >-
  Build or edit Hebrew (or any RTL-language) documents so they are PROPERLY
  right-to-left at the document foundation — not left-to-right with RTL patched
  on top. Use this skill whenever a deliverable contains Hebrew (or Arabic/Farsi)
  and you are creating, generating, editing, converting, or exporting a
  Word/.docx, Excel/.xlsx, PowerPoint/.pptx, PDF, or print-bound HTML file.
  Trigger it even when the user never says "RTL" or "right-to-left" — if the
  output has Hebrew text, reach for this so the result reads right-to-left,
  survives later editing in Word/Excel, isolates embedded English/numbers/phones
  correctly, and renders the same in Word, LibreOffice, and Google Docs. Ships
  scripts to force RTL into a docx/xlsx foundation and to verify the result.
---

# Hebrew / RTL documents

## Why this skill exists (read this first)

Most document generators (docx-js, python-docx, openpyxl, reportlab, raw HTML)
produce **left-to-right documents** by default. When you add Hebrew, two things
can happen, and only one of them is acceptable:

1. **RTL by luck** — you right-align paragraphs and tag individual runs as RTL.
   The Hebrew glyphs *happen* to land right-to-left in one renderer, so it looks
   fine in a quick screenshot. But the document's **foundation is still LTR**:
   the default style, the section, the language are all left-to-right. The
   moment the user opens it in Word and types, new text comes out LTR. Tables,
   lists, and anything you forgot to tag break. This is the trap — it passes a
   glance and fails in real use.

2. **RTL by construction** — right-to-left is set at the **foundation**
   (document defaults, every style, the section, the language). Every paragraph
   — including ones the user adds later — is RTL by inheritance. This is the
   only thing that counts as "proper RTL."

**The golden rule: set RTL at the foundation, not per element.** Per-element
tags are fine as belt-and-suspenders, but they are never sufficient on their own.

A second, subtler trap: **never trust a screenshot to confirm RTL.** Pure-Hebrew
lines render right-to-left in almost any engine because Hebrew letters carry a
strong RTL direction — so a broken LTR document still *looks* RTL at a glance.
The real tell is in mixed lines and in what happens on edit. Always verify with
the script (see Verify), not your eyes.

## Workflow

Whether creating new or editing existing, the shape is the same:

1. **Produce/obtain the file** (build it, or take the user's file).
2. **Force RTL into the foundation** with the script for that format.
3. **Verify** with `check_rtl.py` (and a coordinate check on any PDF).
4. **For PDFs:** export from the corrected Office file, or render from
   `dir="rtl"` HTML — then verify. Never hand-place glyphs with a non-bidi lib.

Dependencies (install on demand): `pip install lxml openpyxl pdfplumber --break-system-packages`.

## Word / .docx

You can build the docx however you like (docx-js, python-docx, a template).
Build it, then run the foundation enforcer — it works on **any** docx, whether
you just generated it or the user handed you an existing file to edit:

```bash
python scripts/rtl_enforce.py INPUT.docx [OUTPUT.docx] [--lang he-IL] [--gutter]
# no OUTPUT -> edits in place. --gutter adds a right-side binding gutter.
```

It injects, at the foundation:
- `docDefaults`: `<w:bidi/>` (paragraphs) + `<w:rtl/>` + `<w:lang w:bidi="he-IL"/>` (runs)
- every paragraph **style**: `<w:bidi/>` + logical-**start** alignment (`jc="start"`, = right in RTL) + run `<w:rtl/>` + lang
- every **section**: `<w:bidi/>` (and `<w:rtlGutter/>` with `--gutter`)

Existing explicit LTR runs (e.g. an English-only run with no `<w:rtl/>`) are
left untouched, so mixed content keeps working. After enforcing, validate the
docx if you have the docx skill's `validate.py`, and always run `check_rtl.py`.

When you author the docx yourself, also: set the Hebrew font (default **David**;
see Typography), set page size **A4**, and align paragraphs to the logical
**start** (`AlignmentType.START`), which is the right edge in RTL.

> ⚠️ **Do NOT use `jc="right"` / `AlignmentType.RIGHT` for RTL text.** Word resolves
> `jc="right"` in a bidi paragraph to the logical *end* — physical **LEFT** — so the
> document reads left-aligned in the user's Word, even though LibreOffice (and any
> PDF exported from it) render it on the right. This exact mismatch passes a PDF
> check and fails in Word. Use `start` (or omit `jc` and let bidi default to start).
> The enforcer writes `jc="start"`, and `check_rtl.py` fails on any `jc="right"`.

See `references/docx.md` for a docx-js skeleton and the exact XML.

## Excel / .xlsx

A right-aligned sheet is **not** an RTL sheet. RTL in Excel means the whole
sheet flows right-to-left: column A on the right, freeze panes and headers
mirrored. Set it per worksheet, then set cell reading order:

```bash
python scripts/rtl_xlsx.py INPUT.xlsx [OUTPUT.xlsx]
# sets ws.sheet_view.rightToLeft = True on every sheet + RTL cell reading order
```

See `references/xlsx.md` for the openpyxl details and number/RTL caveats.

## PowerPoint / .pptx

Set each paragraph's direction to RTL (`<a:pPr rtl="1">`) and align right; set
the text-frame/body accordingly. python-pptx doesn't expose `rtl` directly, so
set it on the paragraph XML. See `references/pptx.md` for the snippet.

## PDF

Two correct paths — pick by where the content comes from:

- **From an Office file** (docx/xlsx/pptx): correct the Office file first (above),
  then export with LibreOffice (`soffice --headless --convert-to pdf`). LibreOffice
  honors the foundation RTL. Then verify the PDF by coordinates.
- **Authored directly** (no Office source): render from an HTML page with
  `<html dir="rtl" lang="he">` using **headless Chromium** (best bidi) or
  WeasyPrint. Use `assets/rtl_template.html` as the starting point. See
  `references/pdf-html.md`.

Never use a non-bidi PDF library (e.g. plain reportlab `drawString`) to place
Hebrew — it lays glyphs left-to-right and silently corrupts the text.

## Mixed LTR inside RTL (important)

The Unicode bidi algorithm handles most embedded English and numbers correctly
inside an RTL paragraph. But **phone numbers, emails, URLs, and version strings**
are fragile — their internal punctuation/digits can reorder (e.g. `050-1234567`
or `a@b.co.il` flipping). Wrap each such token in an LTR isolate so it is always
treated as one left-to-right unit:

```
⁦ ... ⁩   (LRI … PDI)   e.g.  "⁦050-812-2291⁩"
```

In HTML, use `<bdi>` or `<span dir="ltr">`. Do this for phones, emails, URLs,
IBANs, and product/version codes.

## Typography & branding (defaults)

- **Hebrew font: David** (set `w:cs`/`cs` = complex-script font too), fallback
  Arial. If a sandbox lacks David, the `.docx` still carries it for the user's
  Word; PDF previews rendered here may substitute a fallback Hebrew font — note
  that to the user.
- Page size **A4**. Accent palette navy `#1F4E79` / `#2E5496` (override with the
  user's brand hex). Leave a logo slot in the header if a logo is provided.
- Footer pattern: `סודי · <org> · <title> · עמוד X`, with the page number in an
  LTR isolate.

## Verify (never skip, never eyeball)

```bash
python scripts/check_rtl.py FILE.docx                      # foundation checks (authoritative)
python scripts/check_rtl.py FILE.docx --pdf FILE.pdf \
       --anchor "מסמך" --anchor "משתתפים"                  # PDF: anchor word must be rightmost
```

`check_rtl.py` deterministically asserts the docx foundation is RTL (defaults,
all paragraph styles, all sections, Hebrew language tag) **and fails on any
`jc="right"`**, which is the alignment bug that reads left in Word. With `--pdf`
it prints each line's leftmost/rightmost token (the first logical word must be
**rightmost**) and, with `--anchor`, gates on a known word being rightmost on its
line. Exit code is non-zero on failure, so you can wire it into a build.

> ⚠️ **A LibreOffice-exported PDF is not sufficient proof.** LibreOffice right-aligns
> some files that Word left-aligns (the `jc="right"` trap above). Trust the
> deterministic docx checks, and for any client-facing or important document, open
> the result in **Microsoft Word itself** — the user's real app — before declaring
> it correct. A clean PDF preview has burned us before.

## References

- `references/docx.md` — docx-js skeleton, RTL XML, lists, tables (`bidiVisual`).
- `references/xlsx.md` — openpyxl RTL sheet + cell reading order.
- `references/pptx.md` — python-pptx paragraph RTL snippet.
- `references/pdf-html.md` — RTL HTML→PDF via Chromium/WeasyPrint + verification.
- `assets/rtl_template.html` — ready `dir="rtl" lang="he"` print template.
