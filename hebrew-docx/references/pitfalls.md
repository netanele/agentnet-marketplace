# hebrew-docx — Common Pitfalls

Each pitfall is paired with the **symptom** it produces. If a generated Hebrew document looks wrong, work back from the symptom.

## 1. Using python-docx instead of docx-js

**Symptom**: You spend hours hand-patching `<w:bidi/>` and `<w:rtl/>` into XML; some paragraphs render correctly, others don't, with no clear pattern.

**Why it happens**: python-docx's `pPr.append(element)` blindly appends to `<w:pPr>`, but OOXML's `CT_PPrBase` schema requires a strict child order (e.g., `<w:bidi/>` must come before `<w:jc/>`). Out-of-order children are silently dropped by Word — no error, just missing formatting.

**Fix**: Use docx-js (`npm install docx`). It produces canonical schema order automatically. The `Paragraph({ bidirectional: true })` + `TextRun({ rightToLeft: true })` API handles all the XML correctly.

## 2. AlignmentType.RIGHT instead of START

**Symptom**: Most text looks right-aligned in Word for Mac, but in OneDrive web preview, macOS QuickLook, or Word web, short paragraphs anchor to the visual *left*. Long paragraphs look fine because they fill the line.

**Why it happens**: `AlignmentType.RIGHT` emits `<w:jc w:val="right"/>` — interpreted as "visual right of the page" by some renderers. In an RTL paragraph, "visual right" can be the *trailing* edge (where the line ends), not the *leading* edge (where the line starts). Result: short text floats to the wrong side.

**Fix**: Use `AlignmentType.START` (emits `<w:jc w:val="start"/>`). It's direction-aware: in RTL it always means visual right (the start of reading); in LTR it means visual left. This is what Microsoft Word itself emits when you create a Hebrew doc and click "right align."

## 3. Missing *ComplexScript mirrors

**Symptom**: You set `bold: true` and `size: 28` on a TextRun, but the Hebrew text renders at the default size and weight regardless. Latin text in the same run renders correctly.

**Why it happens**: OOXML splits run formatting into two namespaces: regular (Latin) and complex-script (Hebrew/Arabic/Thai). `<w:b/>` only affects Latin chars; you also need `<w:bCs/>` for Hebrew. Same for `<w:sz>` vs `<w:szCs>`, and `<w:i>` vs `<w:iCs>`.

**Fix**: Always pair the regular prop with its complex-script mirror:

```js
new TextRun({
  bold: true,
  boldComplexScript: true,    // <w:bCs/>
  italics: true,
  italicsComplexScript: true, // <w:iCs/>
  size: 28,
  sizeComplexScript: 28,      // <w:szCs/>
})
```

The `he()` helper in `scripts/build.js.template` does this for you.

## 4. Skipping the section-level `<w:bidi/>`

**Symptom**: Document looks correct in Word for Mac but renders entirely LTR when previewed in OneDrive web, SharePoint, or QuickLook. Headings and paragraphs anchor to the left.

**Why it happens**: docx-js doesn't expose `sectPr.bidi`. Without it, the *section* default direction is LTR, and several renderers honor the section direction over per-paragraph `bidi` for whole-section layout decisions (alignment interpretation, indent direction, etc.).

**Fix**: Post-process the generated `.docx` to inject `<w:bidi/>` into every `<w:sectPr>`. The template's post-processing block does this. **Do not** insert at the start of `<w:sectPr>` — the schema requires it after `pgSz`/`pgMar`/`pgNumType`/`cols`/etc. Insert immediately before `<w:docGrid>`.

## 5. Pre-reversing Hebrew text in the source

**Symptom**: Hebrew renders backwards in Word ("םולש" instead of "שלום"). Sometimes only some paragraphs are affected — the ones where you "fixed" the rendering by manually reversing the string.

**Why it happens**: You used `python-bidi`'s `get_display()` (or another reordering library) on the Hebrew text before passing it to docx-js. That's the right thing for matplotlib/Pillow (they don't run the Unicode Bidi Algorithm), but Word *does* run the UBA — so reordering twice (your code + Word) reverses the text.

**Fix**: Store text in **logical order** (typing order). Let Word handle visual reordering at render time via the UBA. Only pre-reverse when generating raster images (matplotlib, Pillow, Cairo).

## 6. Wrong font for complex script

**Symptom**: Hebrew letters render in a generic fallback like "Lucida Grande" or look weirdly thin. Mixed Hebrew/English looks visually inconsistent.

**Why it happens**: You set `font: "Calibri"` (a string), which only sets the Latin font. Hebrew chars fall through to Word's default complex-script font.

**Fix**: Set the font as an object with both keys:

```js
font: {
  ascii: "Calibri",        // Latin chars
  hAnsi: "Calibri",        // Latin chars (high ANSI fallback)
  cs: "David",             // Complex script (Hebrew/Arabic)
  bidirectional: "David",  // Same — this is the OOXML "bidi" font slot
}
```

Word picks per-character based on the Unicode script of each char.

## 7. Forgetting to validate

**Symptom**: Document looks fine when you open it, but Word throws "There was a problem opening the file" warnings, OneDrive shows a generic error, or other downstream tools (parsers, converters) reject it.

**Why it happens**: Schema-violating XML may render in some viewers and break in others. Microsoft's renderer is forgiving; alternative renderers and parsers (LibreOffice, Apache POI, browser-based viewers) are strict.

**Fix**: Always run the Anthropic `docx` skill's validator after building:

```bash
SKILL_DIR=$(find ~/Library/"Application Support"/Claude -name "skills" -type d | grep skills-plugin | head -1)/docx
uv run --with defusedxml --with lxml python "$SKILL_DIR/scripts/office/validate.py" output.docx
```

A passing validation guarantees the file works in every OOXML-compliant viewer, not just Word.

## 8. AppleScript Word automation for new documents

**Symptom**: You try to create a Hebrew Word doc by automating Word.app via AppleScript or the Word MCP. It either fails immediately with `-10006` ("can't set X of Y") on non-ASCII text, or creates a doc but Hebrew renders LTR.

**Why it happens**: AppleScript's text bridge is fragile with non-ASCII payloads, especially for freshly-created blank documents (no `selection` initialized yet). And even when it succeeds, Word's "default paragraph direction" follows the OS's input source — which is usually LTR — so newly-inserted text is LTR by default.

**Fix**: Don't go through AppleScript or the Word app at all for *generating* new documents. Build the `.docx` directly with docx-js (this skill). For *editing* an existing user-supplied template, use the Anthropic `docx` skill's unpack/edit/repack workflow. Reserve AppleScript-based Word MCP for things that genuinely require live Word interaction (e.g., reading the user's currently-open doc).

## 9. Inserting `<w:bidi/>` at the wrong position in `<w:sectPr>`

**Symptom**: Validator fails with: `Element 'pgSz': This element is not expected. Expected is one of (rtlGutter, ...)`.

**Why it happens**: You inserted `<w:bidi/>` as the first child of `<w:sectPr>`. Per OOXML CT_SectPr, `bidi` must come *after* most other section properties.

**Fix**: Insert immediately before `<w:docGrid>`. The template uses this regex:

```js
xml.replace(/(<w:sectPr[^>]*>)([\s\S]*?)(<w:docGrid)/g,
  (m, open, middle, gridOpen) => {
    if (middle.includes("<w:bidi/>")) return m;
    return `${open}${middle}<w:bidi/>${gridOpen}`;
  });
```

Schema order (subset, in order): `headerReference → footerReference → footnotePr → endnotePr → type → pgSz → pgMar → paperSrc → pgBorders → lnNumType → pgNumType → cols → formProt → vAlign → noEndnote → titlePg → textDirection → bidi → rtlGutter → docGrid`.

## 10. Setting one font instead of three

**Symptom**: Mixed Hebrew/English text uses different fonts for the Hebrew vs English portions, but you only set one font name.

**Why it happens**: `font: "David"` (string form) only sets the *Latin* font. Hebrew falls back to the default complex-script font.

**Fix**: Use the object form (see pitfall #6). Or accept it — for documents where Hebrew should use David and English should use Calibri side-by-side, the object form is correct (set `ascii: "Calibri"`, `cs: "David"`).

## Quick diagnostic flowchart

If a Hebrew document looks wrong, ask in this order:

1. Does `qlmanage` preview show Hebrew anchored to the right? **No** → check section-level `<w:bidi/>` (pitfall #4) and `AlignmentType.START` (pitfall #2).
2. Does Hebrew render at the correct size/weight? **No** → check `*ComplexScript` mirrors (pitfall #3).
3. Does Hebrew read correctly (not backwards)? **No** → you pre-reversed text (pitfall #5).
4. Does the Latin font look different from the Hebrew font in surprising ways? Check the font object (pitfalls #6, #10).
5. Does the validator pass? **No** → most likely sectPr injection at wrong position (pitfall #9).
