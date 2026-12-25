# pptx — RTL details

python-pptx doesn't expose paragraph direction directly, so set `rtl="1"` on the
paragraph's XML (`a:pPr`) and align right. Do this for every paragraph that holds
Hebrew.

```python
from pptx import Presentation
from pptx.util import Pt
from pptx.enum.text import PP_ALIGN
from lxml import etree

A = "http://schemas.openxmlformats.org/drawingml/2006/main"

def rtl_paragraph(p):
    """p = a python-pptx _Paragraph"""
    p.alignment = PP_ALIGN.RIGHT
    pPr = p._p.get_or_add_pPr()
    pPr.set("rtl", "1")                       # right-to-left paragraph

prs = Presentation()
slide = prs.slides.add_slide(prs.slide_layouts[5])
tf = slide.shapes.title.text_frame
tf.text = "מצגת בעברית"
for para in tf.paragraphs:
    rtl_paragraph(para)
    for run in para.runs:
        run.font.name = "David"
        run.font.size = Pt(28)
prs.save("deck.pptx")
```

Notes:
- Set `rtl="1"` on **each** paragraph (titles, body, bullets, table cells).
- Use a Hebrew font ("David") on runs.
- For tables in slides, set each cell paragraph RTL the same way.
- Wrap phones/emails/URLs in LTR isolates (`⁦ … ⁩`) inside the text.
- Verify by exporting to PDF (LibreOffice) and eyeballing column/bullet sides, or
  reuse the PDF coordinate check.
