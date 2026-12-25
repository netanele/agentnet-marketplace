# docx — RTL details

The enforcer (`scripts/rtl_enforce.py`) guarantees the **foundation**. Still
author the body correctly so it looks right before enforcement and so
per-element fallbacks exist. Below is the proven docx-js pattern.

## docx-js helpers (RTL-by-default)

```javascript
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
        AlignmentType, HeadingLevel, WidthType, ShadingType, BorderStyle,
        LevelFormat, PageNumber, Footer } = require("docx");

const FONT = "David";                                  // Hebrew font (set cs too via font:)
const R   = (t, o={}) => new TextRun({ text:t, rightToLeft:true, font:FONT, ...o });
const LTR = (s) => "⁦" + s + "⁩";            // isolate phone/email/URL
const P   = (kids, o={}) => new Paragraph({ bidirectional:true, alignment:AlignmentType.START,
              spacing:{after:120, line:276}, children:Array.isArray(kids)?kids:[R(kids)], ...o });
const H1  = (t) => new Paragraph({ heading:HeadingLevel.HEADING_1, bidirectional:true,
              alignment:AlignmentType.START, children:[R(t)] });
```

Key rules:
- **Every paragraph**: `bidirectional:true` + `alignment:START` (logical start =
  right in RTL — **never `RIGHT`**, see warning below). Centered titles use
  `alignment:CENTER` (still set `bidirectional:true`).
- **Every run**: `rightToLeft:true`. Leave English-only runs LTR (omit it) so the
  bidi algorithm isolates them; wrap phone/email/URL with `LTR()`.
- **Font**: docx-js `font:"David"` sets ascii/hAnsi/**cs**/eastAsia — the `cs`
  (complex-script) slot is what Hebrew actually uses.
- **Page size A4**: `size:{ width:11906, height:16838 }`, 1-inch margins (1440 dxa).

> ⚠️ **Never use `AlignmentType.RIGHT` for RTL.** It emits `jc="right"`, which Word
> resolves to the logical *end* = physical **LEFT** in a bidi paragraph — even though
> LibreOffice (and PDFs exported from it) render it on the right, hiding the bug. Use
> `AlignmentType.START`. `check_rtl.py` fails on any `jc="right"`.

## Tables — must be visually RTL

```javascript
new Table({ visuallyRightToLeft:true, width:{size:9026,type:WidthType.DXA},
            columnWidths:[2700,6326], rows:[...] });
```
`visuallyRightToLeft:true` emits `<w:bidiVisual/>` so the **first column is on the
right**. Define columns in reading order (rightmost first). Cell paragraphs use
the same RTL `P()`.

## Lists — real RTL numbering

Use a numbering config with `alignment:AlignmentType.START` and a right-side
hanging indent so bullets/numbers sit on the right:

```javascript
numbering:{ config:[{ reference:"bul", levels:[{ level:0, format:LevelFormat.BULLET,
  text:"•", alignment:AlignmentType.START,
  style:{ paragraph:{ indent:{ right:360, hanging:280 } } } }] }] }
```
Avoid hand-typed `"1. "` numbers for real lists — they don't renumber and the
period can sit oddly. (Section *headings* numbered like "1." / "3.1" as plain
text are fine — the leading number lands on the right under bidi.)

## After building

```bash
python scripts/rtl_enforce.py out.docx          # foundation RTL + he-IL language
python .../docx/scripts/office/validate.py out.docx   # if docx skill present
python scripts/check_rtl.py out.docx            # assert foundation
```

## The foundation XML (what the enforcer writes)

```xml
<!-- styles.xml docDefaults -->
<w:docDefaults>
  <w:rPrDefault><w:rPr><w:rtl/><w:lang w:bidi="he-IL"/></w:rPr></w:rPrDefault>
  <w:pPrDefault><w:pPr><w:bidi/></w:pPr></w:pPrDefault>
</w:docDefaults>
<!-- each paragraph style: <w:pPr><w:bidi/><w:jc w:val="right"/></w:pPr>
                            <w:rPr><w:rtl/><w:lang w:bidi="he-IL"/></w:rPr> -->
<!-- document.xml each <w:sectPr> gets <w:bidi/> (+ <w:rtlGutter/> for binding) -->
```
Element order matters: inside `<w:style>`, `pPr` precedes `rPr`; inside
`<w:docDefaults>`, `rPrDefault` precedes `pPrDefault`. The enforcer handles this.
