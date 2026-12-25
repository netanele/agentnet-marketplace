# PDF (RTL) — details

Two correct paths. Pick by where the content lives.

## A. The content is in an Office file (docx/xlsx/pptx)

Correct the Office file first (`rtl_enforce.py` / `rtl_xlsx.py` / pptx snippet),
then export with LibreOffice — it honors the foundation RTL:

```bash
soffice --headless --convert-to pdf FILE.docx        # or use the docx skill's soffice.py wrapper
```
Then verify the PDF (below). This is the most faithful path when the user also
needs the editable Office file.

## B. Authoring a PDF directly (no Office source)

Render from an HTML page whose root is `dir="rtl" lang="he"`. The browser/engine
does correct bidi; you control typography. Start from `assets/rtl_template.html`.

Preferred — **headless Chromium** (best bidi/shaping):
```bash
google-chrome --headless --disable-gpu --no-sandbox \
  --print-to-pdf=out.pdf --no-pdf-header-footer page.html
# (chromium-browser / chromium / "Google Chrome" all work depending on platform)
```

Fallback — **WeasyPrint**:
```bash
pip install weasyprint --break-system-packages
python -c "from weasyprint import HTML; HTML('page.html').write_pdf('out.pdf')"
```

Never place Hebrew with a non-bidi PDF library (e.g. reportlab `drawString`),
which lays glyphs left-to-right and corrupts the text. If you must use reportlab,
shape with `python-bidi` first — but HTML→Chromium is simpler and more reliable.

## Verify every PDF (don't eyeball)

```bash
python scripts/check_rtl.py SOURCE.docx --pdf out.pdf --anchor "כותרת" --anchor "סיכום"
```
The coordinate check prints each line's leftmost/rightmost token. In correct RTL
the **first logical word of a line is the rightmost token**. Pass `--anchor`
with a word you know starts a line; it gates that the word is rightmost. A
pure-eyeball pass is not enough — broken LTR Hebrew still looks RTL at a glance.

## Fonts
Embed/define a Hebrew font in the HTML/CSS (`font-family: "David", "David CLM",
"Arial", sans-serif;`). If the rendering host lacks David, install Culmus
("David CLM", open source) or accept a Hebrew fallback and tell the user the
final David rendering will appear in their own Word/print pipeline.
