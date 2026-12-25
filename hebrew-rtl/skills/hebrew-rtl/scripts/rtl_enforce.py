#!/usr/bin/env python3
"""
rtl_enforce.py — Make a .docx a *properly* right-to-left (RTL) Hebrew document.

Most tools only set RTL on the runs/paragraphs they happen to emit. That renders
RTL by luck and breaks the moment the file is edited in Word (new text comes out
LTR). This script sets RTL at the document FOUNDATION so it survives editing and
renders consistently across Word / LibreOffice / Google Docs:

  styles.xml
    docDefaults/pPrDefault/pPr   -> <w:bidi/>
    docDefaults/rPrDefault/rPr   -> <w:rtl/> + <w:lang w:bidi="he-IL"/>
    every paragraph <w:style>    -> pPr <w:bidi/> (+ <w:jc w:val="right"/>),
                                    rPr <w:rtl/> + <w:lang w:bidi="he-IL"/>
  document.xml
    every <w:sectPr>             -> <w:bidi/>  (+ optional <w:rtlGutter/>)

Existing explicit LTR runs (e.g. English-only runs without <w:rtl/>) are left
untouched, so mixed LTR content keeps working.

Usage:
  python rtl_enforce.py IN.docx [OUT.docx] [--lang he-IL] [--no-jc] [--gutter]
  (no OUT.docx -> edits in place)
"""
import sys, os, zipfile, shutil, argparse, tempfile
from lxml import etree

# OOXML has no DTDs: entities are never resolved, nothing is fetched, and a part with a DOCTYPE is refused.
PARSER = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, huge_tree=False)


def parse_part(data):
    root = etree.fromstring(data, PARSER)
    if root.getroottree().docinfo.doctype:
        raise ValueError("this file has a DOCTYPE in one of its XML parts; refusing to read it")
    return root

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
def w(t): return f"{{{W}}}{t}"

# canonical child order (subset sufficient for real-world docx) ----------------
PPR_ORDER = ["pStyle","keepNext","keepLines","pageBreakBefore","framePr","widowControl",
    "numPr","suppressLineNumbers","pBdr","shd","tabs","suppressAutoHyphens","kinsoku",
    "wordWrap","overflowPunct","topLinePunct","autoSpaceDE","autoSpaceDN","bidi",
    "adjustRightInd","snapToGrid","spacing","ind","contextualSpacing","mirrorIndents",
    "suppressOverlap","jc","textDirection","textAlignment","textboxTightWrap","outlineLvl",
    "divId","cnfStyle","rPr","sectPr","pPrChange"]
RPR_ORDER = ["rStyle","rFonts","b","bCs","i","iCs","caps","smallCaps","strike","dstrike",
    "outline","shadow","emboss","imprint","noProof","snapToGrid","vanish","webHidden",
    "color","spacing","w","kern","position","sz","szCs","highlight","u","effect","bdr",
    "shd","fitText","vertAlign","rtl","cs","em","lang","eastAsianLayout","specVanish","oMath"]
SECTPR_ORDER = ["headerReference","footerReference","footnotePr","endnotePr","type","pgSz",
    "pgMar","paperSrc","pgBorders","lnNumType","pgNumType","cols","formProt","vAlign",
    "noEndnote","titlePg","textDirection","bidi","rtlGutter","docGrid","printerSettings",
    "sectPrChange"]
STYLE_ORDER = ["name","aliases","basedOn","next","link","autoRedefine","hidden","uiPriority",
    "semiHidden","unhideWhenUsed","qFormat","locked","personal","personalCompose",
    "personalReply","rsid","pPr","rPr","tblPr","trPr","tcPr","tblStylePr"]
DOCDEF_ORDER = ["rPrDefault","pPrDefault"]   # schema requires rPrDefault before pPrDefault

def reorder(parent, order):
    idx = {t:i for i,t in enumerate(order)}
    kids = list(parent)
    kids.sort(key=lambda c: idx.get(etree.QName(c).localname, len(order)))  # stable
    for c in kids: parent.remove(c)
    for c in kids: parent.append(c)

def ensure(parent, tag, order):
    el = parent.find(w(tag))
    if el is None:
        el = etree.SubElement(parent, w(tag))
        reorder(parent, order)
    return el

def set_rtl_ppr(ppr, add_jc):
    ensure(ppr, "bidi", PPR_ORDER)
    if add_jc:
        jc = ensure(ppr, "jc", PPR_ORDER)
        jc.set(w("val"), "start")   # logical start = right in RTL; Word renders jc="right" as physical LEFT under bidi

def set_rtl_rpr(rpr, lang):
    ensure(rpr, "rtl", RPR_ORDER)
    l = ensure(rpr, "lang", RPR_ORDER)
    l.set(w("bidi"), lang)

def child(parent, tag, order=None):
    el = parent.find(w(tag))
    if el is None:
        el = etree.SubElement(parent, w(tag))
        if order:
            reorder(parent, order)
    return el

def process_styles(xml, lang, add_jc):
    root = parse_part(xml)
    # docDefaults (must be first child; rPrDefault before pPrDefault)
    dd = root.find(w("docDefaults"))
    if dd is None:
        dd = etree.Element(w("docDefaults")); root.insert(0, dd)
    rdef = child(dd, "rPrDefault", DOCDEF_ORDER); set_rtl_rpr(child(rdef, "rPr"), lang)
    pdef = child(dd, "pPrDefault", DOCDEF_ORDER); set_rtl_ppr(child(pdef, "pPr"), add_jc)
    # every paragraph style (pPr must precede rPr inside <w:style>)
    for st in root.findall(w("style")):
        if st.get(w("type")) == "paragraph":
            set_rtl_ppr(child(st, "pPr", STYLE_ORDER), add_jc)
            set_rtl_rpr(child(st, "rPr", STYLE_ORDER), lang)
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)

def process_document(xml, gutter):
    root = parse_part(xml)
    for sect in root.iter(w("sectPr")):
        ensure(sect, "bidi", SECTPR_ORDER)
        if gutter:
            ensure(sect, "rtlGutter", SECTPR_ORDER)
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inp"); ap.add_argument("out", nargs="?")
    ap.add_argument("--lang", default="he-IL")
    ap.add_argument("--no-jc", action="store_true", help="do not force right alignment in styles")
    ap.add_argument("--gutter", action="store_true", help="add right-side binding gutter")
    a = ap.parse_args()
    out = a.out or a.inp
    tmp = tempfile.mkdtemp()
    try:
        zin = zipfile.ZipFile(a.inp)
        names = zin.namelist()
        data = {n: zin.read(n) for n in names}
        zin.close()
        if "word/styles.xml" in data:
            data["word/styles.xml"] = process_styles(data["word/styles.xml"], a.lang, not a.no_jc)
        if "word/document.xml" in data:
            data["word/document.xml"] = process_document(data["word/document.xml"], a.gutter)
        tmpzip = os.path.join(tmp, "out.docx")
        with zipfile.ZipFile(tmpzip, "w", zipfile.ZIP_DEFLATED) as zo:
            for n in names:
                zo.writestr(n, data[n])
        shutil.move(tmpzip, out)
        print(f"RTL-enforced: {out}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

if __name__ == "__main__":
    main()
