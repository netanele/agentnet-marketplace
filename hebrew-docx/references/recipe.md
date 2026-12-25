# hebrew-docx — Full Recipe

## One-time setup per project

```bash
mkdir my-hebrew-doc && cd my-hebrew-doc
npm init -y > /dev/null
npm install docx
cp <this-skill-dir>/scripts/build.js.template ./build.js
```

Edit the `OUT_PATH`, `children` array, and any image paths in `build.js`, then:

```bash
node build.js
```

## What the template gives you

The template is a working build script with three reusable helpers:

| Helper | Purpose | RTL props applied |
|---|---|---|
| `he({ text, bold?, italics?, size?, color? })` | Build a TextRun with all RTL props pre-applied | `rightToLeft`, `font.cs`, `font.bidirectional`, `sizeComplexScript`, `boldComplexScript`, `italicsComplexScript` |
| `p(text, opts?)` | Build a Hebrew paragraph | `bidirectional: true`, `alignment: AlignmentType.START` |
| `heading(text, level)` | Build an RTL heading (level 0/1/2) | Same as `p` + Title/Heading1/Heading2 style + bigger size |
| `image(path, widthInches)` | Embed a PNG, preserving aspect ratio | Centered, bidi paragraph (so it stays in RTL flow) |

**You should not edit the helpers** — they encode the validated RTL recipe. Edit only the `children` array.

## The post-processing XML patch

After `Packer.toBuffer()` writes the file, the template unzips it, injects `<w:bidi/>` into every `sectPr` at the OOXML schema-correct position (right before `<w:docGrid>`), then re-zips. This is the only piece docx-js doesn't expose natively.

The injection regex:

```js
xml.replace(/(<w:sectPr[^>]*>)([\s\S]*?)(<w:docGrid)/g,
  (m, open, middle, gridOpen) => {
    if (middle.includes("<w:bidi/>")) return m;
    return `${open}${middle}<w:bidi/>${gridOpen}`;
  });
```

Critical: insert *before* `<w:docGrid>`, not at the start of `<w:sectPr>`. Per OOXML CT_SectPr child order, `bidi` must come after `pgSz`, `pgMar`, `pgNumType`, `cols`, `vAlign`, etc. Inserting at the front violates the schema and the validator will reject the file.

## Validation

The Anthropic `docx` skill ships a validator. Use it after every build:

```bash
SKILL_DIR=$(find ~/Library/"Application Support"/Claude -name "skills" -type d | grep skills-plugin | head -1)/docx
uv run --with defusedxml --with lxml python "$SKILL_DIR/scripts/office/validate.py" path/to/output.docx
```

Expected output:
```
Paragraphs: 0 → N (+N)
All validations PASSED!
```

If validation fails on `<w:sectPr>`, the bidi injection went into the wrong position — see the regex above.

## Visual verification (macOS)

```bash
qlmanage -t -s 1400 -o /tmp/preview output.docx
# View the PNG that's produced
```

QuickLook is not a perfect Word renderer but it catches gross alignment failures. For a definitive check, open in Microsoft Word — it's the renderer most users will use.

## Embedding images / diagrams

The `image(path, widthInches)` helper auto-probes PNG dimensions to preserve aspect ratio:

```js
const data = fs.readFileSync(path);
const pngWidth  = data.readUInt32BE(16);   // PNG IHDR width
const pngHeight = data.readUInt32BE(20);   // PNG IHDR height
```

This works for PNG files. For JPEG, swap to `type: "jpg"` and use a different probe (e.g., `image-size` npm package).

Place images inside `Paragraph` blocks with `bidirectional: true` so they stay aligned with the surrounding RTL text flow:

```js
new Paragraph({
  alignment: AlignmentType.CENTER,
  bidirectional: true,
  children: [new ImageRun({ ... })],
})
```

## Default styles (document-level RTL)

The template sets `default.document.run` and `default.heading1`/`heading2`/`title` style overrides with full RTL props. This means **anyone editing the document later** in Word — adding paragraphs, copy-pasting Hebrew text, inserting headings — will get RTL formatting automatically without manual fixing.

```js
styles: {
  default: {
    document: {
      run: { font: "David", size: 22, rightToLeft: true },
      paragraph: { bidirectional: true, alignment: AlignmentType.START },
    },
    heading1: { run: { ..., rightToLeft: true }, paragraph: { bidirectional: true, ... } },
    // ...
  }
}
```

## Font choices

| Font | Style | When to use |
|---|---|---|
| `David` | Serif | Official documents, government correspondence, legal/contracts, RFI/RFP responses |
| `Arial Hebrew` | Sans-serif | UI mockups, internal memos, casual documents |
| `Frank Ruehl` | Serif | Academic publishing, books, long-form |
| `Narkisim` | Decorative | Headings only, never body text |

Always set both `font.ascii`/`font.hAnsi` (for Latin chars in mixed runs) AND `font.cs`/`font.bidirectional` (for Hebrew chars). Word picks per-character based on the script.

## Page setup

US Letter with 0.7"–0.8" margins reads well for Hebrew. A4 (the docx-js default if you don't set page size) is fine for Israeli/European audiences.

```js
properties: {
  page: {
    size: { width: 12240, height: 15840 },  // US Letter, DXA units
    margin: { top: 1008, right: 1152, bottom: 1008, left: 1152 },
  },
}
```

DXA units: 1440 = 1 inch. So 1008 DXA = 0.7", 1152 DXA = 0.8".

## Mixed Hebrew + Latin text

Mixed strings (e.g., "שכבת ה-API מבוססת Google Cloud") work automatically when bidi is correctly set on the paragraph. The Unicode Bidi Algorithm (UBA) handles per-character direction at render time — no manual reordering needed. **Do not pre-reverse Hebrew text in the source.** Store text in logical (typing) order; let Word run the UBA.

This is the opposite of matplotlib/Pillow, where you must pre-reverse Hebrew with `python-bidi` because they don't run the UBA.

## When you have hundreds of paragraphs

For large documents, generate the `children` array programmatically:

```js
const sections = [
  { heading: "1. רקע", paragraphs: ["...", "..."] },
  { heading: "2. שיטה", paragraphs: ["..."] },
];

const children = sections.flatMap(s => [
  heading(s.heading, 1),
  ...s.paragraphs.map(text => p(text)),
]);
```

The helpers compose cleanly because they all return docx-js `Paragraph` objects.
