---
name: hebrew-docx
description: Generate Hebrew right-to-left (RTL) Word .docx files with native-quality formatting via docx-js. Prefer over python-docx for any RTL document.
when_to_use: Creating any Word document containing Hebrew text; fixing an existing .docx that "isn't aligned right," renders LTR, has misplaced punctuation, or reads backwards.
---

# hebrew-docx — Native Hebrew RTL Word Documents

## When to use

Trigger this skill the moment a Word document needs to contain right-to-left text. Even a *single* Hebrew line in an otherwise-English document benefits — once one paragraph is RTL, the whole document needs the three-layer RTL model below to render consistently across Word desktop, Word web, OneDrive preview, and macOS QuickLook.

## Why docx-js, not python-docx

python-docx is the obvious first instinct for Python users, but it treats RTL as an XML edge case. You end up hand-patching `<w:bidi/>` and `<w:rtl/>` elements, and python-docx's blind `pPr.append()` violates OOXML's strict child-element order — which Word silently ignores rather than erroring on. **The result looks "almost right" but punctuation jumps, mixed Latin/Hebrew tokens land in the wrong slot, and short paragraphs render at the visual left.**

docx-js (`npm install docx`) exposes RTL as first-class typed properties:
- `Paragraph({ bidirectional: true })` → `<w:bidi/>` on `pPr`
- `TextRun({ rightToLeft: true })` → `<w:rtl/>` on `rPr`
- `TextRun({ font: { cs: "David", bidirectional: "David" } })` → `<w:rFonts w:cs="David"/>`
- `TextRun({ size: 22, sizeComplexScript: true })` → both `<w:sz>` and `<w:szCs>` (Hebrew face inherits same size)
- `boldComplexScript`, `italicsComplexScript` — same mirroring for weight/style

docx-js produces canonical schema order automatically.

## The three-layer RTL model

Native Hebrew Word documents have RTL declared at three independent layers. Skipping any one of them produces visible bugs:

| Layer | Where | Element | Symptom if missing |
|---|---|---|---|
| **Section** | `sectPr` | `<w:bidi/>` | Some renderers (OneDrive web, QuickLook) fall back to LTR alignment for the whole section |
| **Paragraph** | `pPr` (every `<w:p>`) | `<w:bidi/>` + `<w:jc w:val="start"/>` | Lines wrap LTR; punctuation on wrong end |
| **Run** | `rPr` (every `<w:r>`) | `<w:rtl/>` + `<w:rFonts w:cs="…"/>` | Mixed Latin/Hebrew tokens jump positions; Hebrew renders in wrong font |

**Use `AlignmentType.START`, never `RIGHT`.** `RIGHT` emits `<w:jc w:val="right"/>` which several renderers interpret as *visual* right-of-page — in an RTL paragraph that's the *trailing* edge, so short paragraphs visually anchor to the left. `START` emits `<w:jc w:val="start"/>` which is direction-aware: in RTL it's visual-right, in LTR it's visual-left. This matches what native Word produces.

## Workflow

1. **Set up a build directory** with `npm install docx` (one-time per project).
2. **Copy `scripts/build.js.template`** and fill in your content. The template encodes all three RTL layers correctly — adapt the `children` array, don't redesign the helpers.
3. **Run `node build.js`**. It emits the `.docx` and post-processes the XML to inject `<w:bidi/>` into `sectPr` at the schema-correct position (right before `<w:docGrid>`). docx-js doesn't expose section-level bidi, so this XML patch is required.
4. **Validate** with the Anthropic `docx` skill's validator: `python scripts/office/validate.py <output.docx>`. If validation fails, the schema-order injector is the most likely culprit — see `references/pitfalls.md`.
5. **Visually verify** with `qlmanage -t -s 1400 -o /tmp/preview <output.docx>` (macOS) or by opening in Word.

For full setup commands, helper rationale, and embedding diagrams/images, see `references/recipe.md`.

## Defaults that match native Hebrew Word documents

- **Font**: `David` (classic Hebrew serif, ships with Word and macOS, signals "official document"). For sans-serif use `Arial Hebrew`. Always set both the Latin font (via `font.ascii`/`font.hAnsi`) and the complex-script font (via `font.cs`/`font.bidirectional`) — same run can carry both, Word picks based on the script of each character.
- **Latin fallback**: `Calibri` or `Arial`. Mixed Hebrew/English is normal in Israeli technical documents and the Latin face renders the English tokens.
- **Size**: pass the same value to both `size` and `sizeComplexScript`. They're independent properties; if you only set `size`, the Hebrew face renders at the style default which is usually wrong.
- **Page margins**: 0.7"/0.8" (slightly tighter than US letter defaults) reads better with Hebrew justified text.

## Common pitfalls

See `references/pitfalls.md` for the complete list. The high-frequency ones:

- ❌ Using `AlignmentType.RIGHT` instead of `AlignmentType.START`
- ❌ Skipping `*ComplexScript` mirrors → Hebrew renders at default size/weight regardless of run formatting
- ❌ Skipping section-level `<w:bidi/>` → OneDrive web preview shows everything LTR
- ❌ Inserting `<w:bidi/>` into `sectPr` at the wrong position (must be right before `<w:docGrid>`)
- ❌ Reaching for python-docx because "I already have Python set up" — it costs more debugging time than installing Node

## Files in this skill

- `scripts/build.js.template` — the canonical docx-js + RTL build script. Copy, edit `children` array, run.
- `references/recipe.md` — full recipe: setup commands, helper-function rationale, image/diagram embedding, validation commands.
- `references/pitfalls.md` — what not to do, with the symptom each pitfall produces so you can diagnose existing broken files.
