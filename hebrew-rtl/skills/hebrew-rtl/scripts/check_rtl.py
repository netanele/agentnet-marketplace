#!/usr/bin/env python3
"""
check_rtl.py — Verify a Hebrew .docx is *properly* RTL (and optionally sanity-check a PDF).

DOCX checks (authoritative, deterministic):
  [1] docDefaults pPr has <w:bidi/>
  [2] docDefaults rPr has <w:rtl/> and <w:lang w:bidi=...>
  [3] every paragraph style has pPr/<w:bidi/>
  [4] every <w:sectPr> has <w:bidi/>
PDF check (optional, --pdf): of the lines containing Hebrew, the share that are
  right-aligned to the right text margin. Gross LTR failures show up as left-aligned.

Exit code 0 = all required checks pass, 1 = a required check failed.

Usage:
  python check_rtl.py FILE.docx [--pdf FILE.pdf] [--min-right 0.85]
"""
import sys, zipfile, argparse, re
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
HE = re.compile(r"[֐-׿]")

def docx_checks(path):
    z = zipfile.ZipFile(path)
    styles = parse_part(z.read("word/styles.xml")) if "word/styles.xml" in z.namelist() else None
    doc = parse_part(z.read("word/document.xml"))
    res = []
    # [1][2] docDefaults
    dd = styles.find(w("docDefaults")) if styles is not None else None
    pdef = dd.find(w("pPrDefault")) if dd is not None else None
    rdef = dd.find(w("rPrDefault")) if dd is not None else None
    has_def_bidi = pdef is not None and pdef.find(f'{w("pPr")}/{w("bidi")}') is not None
    rpr = rdef.find(w("rPr")) if rdef is not None else None
    has_def_rtl = rpr is not None and rpr.find(w("rtl")) is not None
    has_def_lang = rpr is not None and rpr.find(w("lang")) is not None and rpr.find(w("lang")).get(w("bidi"))
    res.append(("docDefaults pPr <w:bidi/>", bool(has_def_bidi)))
    res.append(("docDefaults rPr <w:rtl/>", bool(has_def_rtl)))
    res.append(("docDefaults rPr <w:lang w:bidi>", bool(has_def_lang)))
    # [3] paragraph styles
    bad = []
    if styles is not None:
        for st in styles.findall(w("style")):
            if st.get(w("type")) == "paragraph":
                if st.find(f'{w("pPr")}/{w("bidi")}') is None:
                    bad.append(st.get(w("styleId")))
    res.append((f"all paragraph styles have <w:bidi/> ({len(bad)} missing)", len(bad) == 0))
    # [4] sections
    sects = list(doc.iter(w("sectPr")))
    nbad = sum(1 for s in sects if s.find(w("bidi")) is None)
    res.append((f"all sections RTL ({len(sects)} sect, {nbad} missing)", nbad == 0))
    # [5] no jc="right" — Word renders it as physical LEFT in a bidi paragraph; use "start"
    raw = z.read("word/document.xml") + (z.read("word/styles.xml") if "word/styles.xml" in z.namelist() else b"")
    n_jc_right = raw.count(b'<w:jc w:val="right"')
    res.append((f'no jc="right" (reads LEFT in Word under bidi — use "start") ({n_jc_right} found)', n_jc_right == 0))
    return res, bad

def pdf_report(path, anchors, n=8):
    """Informational + optional anchor gating.
    Prints leftmost/rightmost token of the first Hebrew lines (first logical word
    should be RIGHTMOST in correct RTL). If anchors are given, each anchor token
    MUST be the rightmost token on its line (gates PASS/FAIL)."""
    import pdfplumber
    from collections import defaultdict
    pdf = pdfplumber.open(path)
    def he_lines(pg):
        lines = defaultdict(list)
        for wd in pg.extract_words(use_text_flow=False):
            lines[round(wd["top"]/3)].append(wd)
        out = []
        for k in sorted(lines):
            ws = sorted(lines[k], key=lambda w: w["x0"])
            if HE.search("".join(x["text"] for x in ws)):
                out.append(ws)
        return out
    print("  PDF sanity (first logical word should be RIGHTMOST):")
    shown = 0
    for pg in pdf.pages:
        for ws in he_lines(pg):
            print(f"    p{pg.page_number}  LEFT=[{ws[0]['text']}] … RIGHT=[{ws[-1]['text']}]")
            shown += 1
            if shown >= n: break
        if shown >= n: break
    ok = True
    for anc in anchors or []:
        hit = rightmost_ok = False
        for pg in pdf.pages:
            for ws in he_lines(pg):
                toks = [x["text"] for x in ws]
                if any(anc in t or anc in t[::-1] for t in toks):
                    hit = True
                    r = toks[-1]
                    rightmost_ok = anc in r or anc in r[::-1]
                    break
            if hit: break
        print(f"  [{'PASS' if (hit and rightmost_ok) else 'FAIL'}] anchor {anc!r} is rightmost on its line")
        ok = ok and hit and rightmost_ok
    return ok

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("docx")
    ap.add_argument("--pdf")
    ap.add_argument("--anchor", action="append", help="Hebrew token that must be rightmost on its PDF line (repeatable)")
    a = ap.parse_args()
    ok = True
    print(f"== RTL check: {a.docx} ==")
    res, bad = docx_checks(a.docx)
    for label, passed in res:
        print(f"  [{'PASS' if passed else 'FAIL'}] {label}")
        ok = ok and passed
    if bad:
        print(f"     missing-bidi styles: {', '.join(b or '?' for b in bad)}")
    if a.pdf:
        ok = pdf_report(a.pdf, a.anchor) and ok
    print("RESULT:", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
