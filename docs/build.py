#!/usr/bin/env python3
"""Build the paper from docs/chapters/*.md.

Outputs (in docs/):
  paper.docx  Word master (cover page, contents, page numbers, styled tables). Print or "Save as PDF" from Word if you like.
  paper.pdf   the same document converted by LibreOffice
  paper.md    one GitHub-flavoured Markdown file

Requires: pandoc, python-docx, LibreOffice (soffice) and, for the contents page numbers, pdftotext (poppler).
Run from anywhere:  python docs/build.py
"""
import copy, glob, os, re, subprocess, sys, tempfile
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor, Emu

D = os.path.dirname(os.path.abspath(__file__))
NAVY, RED, ORANGE, INK, GREY = '0B3D62', 'D62828', 'F4A259', '1B1F24', '555555'
BODY_FONT, CODE_FONT = 'Calibri', 'Courier New'

TITLE = 'Reverse Engineering and Modding Need for Speed: Porsche Unleashed (2000)'
SUBTITLE = ('Decompilation, data-format analysis, binary patching, rebuilt game modes and '
            'procedural track generation on a 26-year-old game')
AUTHOR = 'yehiadaebes  ·  with AI assistance from Claude (Anthropic)'
DATE = 'November 2026'
STATS = [('5,841', 'functions decompiled'), ('260', 'bytes changed in the final exe'),
         ('9', 'cars on the grid (was 8)'), ('1,204', 'parts (was 683)'),
         ('34', 'Factory Driver missions rebuilt'), ('245', 'Evolution opponents with ultra parts'),
         ('3', 'new tracks from GPS routes')]


# ----------------------------------------------------------------- markdown
def read_chapters():
    parts = [open(f, encoding='utf-8').read() for f in sorted(glob.glob(D + '/chapters/*.md'))]
    full = '\n\n'.join(parts).replace('](../figures/', '](figures/')   # chapters link up one folder so GitHub shows them
    m = re.match(r'---\n(.*?)\n---\n', full, re.S)
    return full[m.end():] if m else full


def github_markdown(body):
    md = re.sub(r'^\\newpage\s*$', '', body, flags=re.M)
    md = re.sub(r'(\!\[[^\]]*\]\([^)]*\))\{[^}]*\}', r'\1', md)
    md = re.sub(r' \{\.part\}', '', md)
    md = re.sub(r'\n{3,}', '\n\n', md)
    head = ('# ' + TITLE + '\n\n*' + SUBTITLE + '*\n\n**Author:** ' + AUTHOR + ' · **' + DATE + '**\n\n'
            '> Word and PDF versions: [`paper.docx`](paper.docx), [`paper.pdf`](paper.pdf).\n\n')
    open(D + '/paper.md', 'w', encoding='utf-8').write(head + md)


def pandoc_source(body):
    """Markdown for pandoc -> docx: no manual page breaks, Part headings become a custom style."""
    s = re.sub(r'^\\newpage\s*$', '', body, flags=re.M)
    s = re.sub(r'^# (Part [IVX]+ — .*?) \{\.part\}\s*$',
               lambda m: '::: {custom-style="Part Title"}\n' + m.group(1) + '\n:::', s, flags=re.M)
    return re.sub(r'\n{3,}', '\n\n', s)


# ------------------------------------------------------------ docx helpers

PPR_ORDER = ['pStyle','keepNext','keepLines','pageBreakBefore','framePr','widowControl','numPr','suppressLineNumbers','pBdr','shd','tabs','suppressAutoHyphens','kinsoku','wordWrap','overflowPunct','topLinePunct','autoSpaceDE','autoSpaceDN','bidi','adjustRightInd','snapToGrid','spacing','ind','contextualSpacing','mirrorIndents','suppressOverlap','jc','textDirection','textAlignment','textboxTightWrap','outlineLvl','divId','cnfStyle','rPr','sectPr','pPrChange']
TBLPR_ORDER = ['tblStyle','tblpPr','tblOverlap','bidiVisual','tblStyleRowBandSize','tblStyleColBandSize','tblW','jc','tblCellSpacing','tblInd','tblBorders','shd','tblLayout','tblCellMar','tblLook','tblCaption','tblDescription']
TCPR_ORDER = ['cnfStyle','tcW','gridSpan','hMerge','vMerge','tcBorders','shd','noWrap','tcMar','textDirection','tcFitText','vAlign','hideMark']
RPR_ORDER = ['rStyle','rFonts','b','bCs','i','iCs','caps','smallCaps','strike','dstrike','outline','shadow','emboss','imprint','noProof','snapToGrid','vanish','webHidden','color','spacing','w','kern','position','sz','szCs','highlight','u','effect','bdr','shd','fitText','vertAlign','rtl','cs','em','lang','eastAsianLayout','specVanish','oMath']


def _reorder(el, order):
    kids = list(el)
    def key(k):
        name = k.tag.split('}')[1]
        return order.index(name) if name in order else len(order)
    kids_sorted = sorted(kids, key=key)
    if kids_sorted != kids:
        for k in kids: el.remove(k)
        for k in kids_sorted: el.append(k)


def normalise_xml(root):
    """Put property children in the order the Word schema requires (Word can reject a file otherwise)."""
    for tag, order in (('w:pPr', PPR_ORDER), ('w:tblPr', TBLPR_ORDER), ('w:tcPr', TCPR_ORDER), ('w:rPr', RPR_ORDER)):
        for el in root.iter(qn(tag)):
            _reorder(el, order)

def set_shading(el_pr, fill):
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear'); shd.set(qn('w:color'), 'auto'); shd.set(qn('w:fill'), fill)
    el_pr.append(shd)


def para_border(pPr, side, color, sz=12, space=1, val='single'):
    b = pPr.find(qn('w:pBdr'))
    if b is None:
        b = OxmlElement('w:pBdr'); pPr.append(b)
    e = OxmlElement('w:' + side)
    e.set(qn('w:val'), val); e.set(qn('w:sz'), str(sz)); e.set(qn('w:space'), str(space)); e.set(qn('w:color'), color)
    b.append(e)


def style_font(st, name, size=None, bold=None, italic=None, color=None):
    st.font.name = name
    rpr = st.element.get_or_add_rPr()
    rf = rpr.find(qn('w:rFonts'))
    if rf is None:
        rf = OxmlElement('w:rFonts'); rpr.insert(0, rf)
    for a in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'):
        rf.set(qn(a), name)
    for a in ('w:asciiTheme', 'w:hAnsiTheme', 'w:cstheme', 'w:eastAsiaTheme'):
        if rf.get(qn(a)) is not None:
            del rf.attrib[qn(a)]
    if size: st.font.size = Pt(size)
    if bold is not None: st.font.bold = bold
    if italic is not None: st.font.italic = italic
    if color: st.font.color.rgb = RGBColor.from_string(color)


def make_reference(path):
    """Reference docx with the styles pandoc will use."""
    data = subprocess.check_output(['pandoc', '-o', '/dev/stdout', '--print-default-data-file', 'reference.docx'])
    open(path, 'wb').write(data)
    d = Document(path)
    sec = d.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.0)
    sec.top_margin = sec.bottom_margin = Cm(2.0)
    S = d.styles

    def get(name, kind=1):
        try:
            return S[name]
        except KeyError:
            return S.add_style(name, kind)

    for n in ('Normal', 'Body Text', 'First Paragraph', 'Compact'):
        st = get(n); style_font(st, BODY_FONT, 10.5, color=INK)
        pf = st.paragraph_format; pf.space_before = Pt(0); pf.space_after = Pt(6 if n != 'Compact' else 2)
        pf.line_spacing = 1.12
    h1 = get('Heading 1'); style_font(h1, BODY_FONT, 22, True, False, NAVY)
    h1.paragraph_format.space_before = Pt(0); h1.paragraph_format.space_after = Pt(10)
    h1.paragraph_format.page_break_before = True; h1.paragraph_format.keep_with_next = True
    para_border(h1.element.get_or_add_pPr(), 'bottom', RED, sz=18, space=3)
    h2 = get('Heading 2'); style_font(h2, BODY_FONT, 14.5, True, False, NAVY)
    h2.paragraph_format.space_before = Pt(14); h2.paragraph_format.space_after = Pt(4); h2.paragraph_format.keep_with_next = True
    h3 = get('Heading 3'); style_font(h3, BODY_FONT, 12, True, False, '333333')
    h3.paragraph_format.space_before = Pt(10); h3.paragraph_format.space_after = Pt(3); h3.paragraph_format.keep_with_next = True
    for n in ('Title', 'Subtitle', 'Author', 'Date', 'Abstract'):
        style_font(get(n), BODY_FONT, 12)
    pt = get('Part Title'); pt.base_style = S['Normal']
    style_font(pt, BODY_FONT, 34, True, False, RED)
    pt.paragraph_format.page_break_before = True
    pt.paragraph_format.space_before = Cm(8); pt.paragraph_format.space_after = Cm(1)
    pt.paragraph_format.keep_with_next = False
    sc = get('Source Code'); style_font(sc, CODE_FONT, 8, color='1B1F24')
    sc.paragraph_format.space_before = Pt(4); sc.paragraph_format.space_after = Pt(8); sc.paragraph_format.line_spacing = 1.0
    sc.paragraph_format.left_indent = Cm(0.15); sc.paragraph_format.keep_together = True
    pPr = sc.element.get_or_add_pPr(); set_shading(pPr, 'F1F4F7')
    for side in ('top', 'left', 'bottom', 'right'):
        para_border(pPr, side, 'D6DDE4', sz=4, space=4)
    vc = get('Verbatim Char', 2); style_font(vc, CODE_FONT, 9, color='7A1F1F')
    bt = get('Block Text'); style_font(bt, BODY_FONT, 10, italic=False, color='3A2020')
    bt.paragraph_format.left_indent = Cm(0.4); bt.paragraph_format.right_indent = Cm(0.2)
    bt.paragraph_format.space_before = Pt(6); bt.paragraph_format.space_after = Pt(8)
    bpPr = bt.element.get_or_add_pPr(); set_shading(bpPr, 'FDF3F3'); para_border(bpPr, 'left', RED, sz=24, space=8)
    cap = get('Image Caption'); style_font(cap, BODY_FONT, 9, italic=True, color=GREY)
    cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER; cap.paragraph_format.space_after = Pt(10)
    for n in ('Captioned Figure', 'Figure'):
        get(n).paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        get(n).paragraph_format.keep_with_next = True
    for n, ind in (('TOC 1', 0), ('TOC 2', 0.6)):
        st = get(n); style_font(st, BODY_FONT, 10 if n == 'TOC 2' else 10.5, n == 'TOC 1', False, INK)
        st.paragraph_format.left_indent = Cm(ind); st.paragraph_format.space_after = Pt(1 if n == 'TOC 2' else 2)
        st.paragraph_format.space_before = Pt(5 if n == 'TOC 1' else 0)
    ft = get('Footer'); style_font(ft, BODY_FONT, 8.5, color='666666')
    normalise_xml(d.styles.element)
    d.save(path)


def shade_cell(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr(); set_shading(tcPr, fill)


def cell_borders(tbl, color='D6DDE4', sz=4, inside=True):
    tblPr = tbl._tbl.tblPr
    b = OxmlElement('w:tblBorders')
    for side in ('top', 'left', 'bottom', 'right') + (('insideH', 'insideV') if inside else ()):
        e = OxmlElement('w:' + side); e.set(qn('w:val'), 'single'); e.set(qn('w:sz'), str(sz))
        e.set(qn('w:space'), '0'); e.set(qn('w:color'), color); b.append(e)
    for old in tblPr.findall(qn('w:tblBorders')):
        tblPr.remove(old)
    tblPr.append(b)


def cell_margins(tbl, top=40, bottom=40, left=80, right=80):
    tblPr = tbl._tbl.tblPr
    m = OxmlElement('w:tblCellMar')
    for k, v in (('top', top), ('left', left), ('bottom', bottom), ('right', right)):
        e = OxmlElement('w:' + k); e.set(qn('w:w'), str(v)); e.set(qn('w:type'), 'dxa'); m.append(e)
    for old in tblPr.findall(qn('w:tblCellMar')):
        tblPr.remove(old)
    tblPr.append(m)


def fix_table(tbl, text_width_cm=17.0):
    """Header shading, borders, readable font size and column widths proportional to content."""
    cell_borders(tbl); cell_margins(tbl)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    tblPr = tbl._tbl.tblPr
    for tag in ('w:tblW', 'w:tblLayout'):
        for old in tblPr.findall(qn(tag)):
            tblPr.remove(old)
    w = OxmlElement('w:tblW'); w.set(qn('w:w'), str(int(text_width_cm / 2.54 * 1440))); w.set(qn('w:type'), 'dxa'); tblPr.append(w)
    lay = OxmlElement('w:tblLayout'); lay.set(qn('w:type'), 'fixed'); tblPr.append(lay)
    rows = tbl.rows
    ncol = len(rows[0].cells)
    weights = [1.0] * ncol
    for c in range(ncol):
        lens = []
        for r in rows:
            try:
                lens.append(len(r.cells[c].text))
            except IndexError:
                pass
        longest = max(lens or [1]); mean = sum(lens) / max(len(lens), 1)
        weights[c] = max(4.0, min(0.5 * longest + 0.5 * mean, 70.0)) ** 0.9
    tot = sum(weights)
    widths = [max(1.3, text_width_cm * x / tot) for x in weights]
    scale = text_width_cm / sum(widths); widths = [x * scale for x in widths]
    grid = tbl._tbl.tblGrid
    for gc, wd in zip(grid.findall(qn('w:gridCol')), widths):
        gc.set(qn('w:w'), str(int(wd / 2.54 * 1440)))
    for ri, r in enumerate(rows):
        trPr = r._tr.get_or_add_trPr()
        cs = OxmlElement('w:cantSplit'); trPr.append(cs)
        if ri == 0:
            th = OxmlElement('w:tblHeader'); trPr.append(th)
        for ci, cell in enumerate(r.cells):
            cell.width = Cm(widths[ci])
            if ri == 0:
                shade_cell(cell, NAVY)
            elif ri % 2 == 0:
                shade_cell(cell, 'F5F8FB')
            for p in cell.paragraphs:
                p.paragraph_format.space_after = Pt(0); p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.line_spacing = 1.0
                p.paragraph_format.keep_together = True
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                for run in p.runs:
                    run.font.size = Pt(8.5)
                    if ri == 0:
                        run.font.bold = True; run.font.color.rgb = RGBColor(255, 255, 255)
                if not p.runs:
                    pass


def add_field(paragraph, instr, placeholder='1'):
    def fc(t):
        r = OxmlElement('w:r'); e = OxmlElement('w:fldChar'); e.set(qn('w:fldCharType'), t); r.append(e); return r
    r1 = fc('begin')
    r2 = OxmlElement('w:r'); it = OxmlElement('w:instrText'); it.set(qn('xml:space'), 'preserve'); it.text = ' %s ' % instr; r2.append(it)
    r3 = fc('separate')
    r4 = OxmlElement('w:r'); t = OxmlElement('w:t'); t.text = placeholder; r4.append(t)
    r5 = fc('end')
    for r in (r1, r2, r3, r4, r5):
        paragraph._p.append(r)


def add_run(p, text, size=None, bold=None, color=None, font=None, italic=None):
    r = p.add_run(text)
    if size: r.font.size = Pt(size)
    if bold is not None: r.font.bold = bold
    if italic is not None: r.font.italic = italic
    if color: r.font.color.rgb = RGBColor.from_string(color)
    if font:
        r.font.name = font
        rpr = r._r.get_or_add_rPr(); rf = rpr.find(qn('w:rFonts'))
        for a in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'):
            rf.set(qn(a), font)
    return r


def build_cover(doc):
    """One full-page navy table cell: reliable in Word and LibreOffice (no CSS, no floating shapes)."""
    body = doc.element.body
    first = body[0]
    tbl = doc.add_table(rows=1, cols=1)
    tbl_el = tbl._tbl
    body.remove(tbl_el); first.addprevious(tbl_el)
    cell_borders(tbl, color=NAVY, sz=2, inside=False)
    cell_margins(tbl, 0, 0, 0, 0)
    tbl.autofit = False
    tblPr = tbl._tbl.tblPr
    for old in tblPr.findall(qn('w:tblW')): tblPr.remove(old)
    w = OxmlElement('w:tblW'); w.set(qn('w:w'), str(int(17.0 / 2.54 * 1440))); w.set(qn('w:type'), 'dxa'); tblPr.append(w)
    lay = OxmlElement('w:tblLayout'); lay.set(qn('w:type'), 'fixed'); tblPr.append(lay)
    tbl._tbl.tblGrid.findall(qn('w:gridCol'))[0].set(qn('w:w'), str(int(17.0 / 2.54 * 1440)))
    row = tbl.rows[0]
    trPr = row._tr.get_or_add_trPr()
    h = OxmlElement('w:trHeight'); h.set(qn('w:val'), str(int(24.6 / 2.54 * 1440))); h.set(qn('w:hRule'), 'exact'); trPr.append(h)
    cell = row.cells[0]; cell.width = Cm(17.0); shade_cell(cell, NAVY)
    tcPr = cell._tc.get_or_add_tcPr()
    va = OxmlElement('w:vAlign'); va.set(qn('w:val'), 'center'); tcPr.append(va)
    mar = OxmlElement('w:tcMar')
    for k, v in (('top', 400), ('left', 900), ('bottom', 400), ('right', 900)):
        e = OxmlElement('w:' + k); e.set(qn('w:w'), str(v)); e.set(qn('w:type'), 'dxa'); mar.append(e)
    tcPr.append(mar)

    def para(text='', size=11, bold=False, color='FFFFFF', after=6, before=0, italic=False, spacing=None):
        p = cell.add_paragraph()
        p.paragraph_format.space_after = Pt(after); p.paragraph_format.space_before = Pt(before)
        p.paragraph_format.line_spacing = 1.05
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        if text:
            r = add_run(p, text, size, bold, color, BODY_FONT, italic)
            if spacing:
                sp = OxmlElement('w:spacing'); sp.set(qn('w:val'), str(spacing)); r._r.get_or_add_rPr().append(sp)
        return p

    cell.paragraphs[0].paragraph_format.space_after = Pt(0)
    para('REVERSE ENGINEERING  ·  DATA ANALYSIS  ·  BINARY PATCHING', 9.5, True, ORANGE, after=18, spacing=40)
    para('Reverse Engineering and Modding', 25, True, 'FFFFFF', after=0)
    para('Need for Speed: Porsche Unleashed (2000)', 25, True, 'FFFFFF', after=14)
    para(SUBTITLE, 13, False, 'CFE3F2', after=26, italic=True)
    for num, label in STATS:
        p = para('', after=5)
        add_run(p, num + '   ', 20, True, ORANGE, BODY_FONT)
        add_run(p, label, 11, False, 'CFE3F2', BODY_FONT)
    para('', after=22)
    para(AUTHOR, 11.5, False, 'FFFFFF', after=2)
    para(DATE, 11.5, False, 'CFE3F2', after=0)
    # paragraph after the table, tiny so that it cannot spill onto a second page
    tail = OxmlElement('w:p')
    ppr = OxmlElement('w:pPr'); sp = OxmlElement('w:spacing'); sp.set(qn('w:before'), '0'); sp.set(qn('w:after'), '0'); sp.set(qn('w:line'), '20'); sp.set(qn('w:lineRule'), 'exact')
    ppr.append(sp); rpr = OxmlElement('w:rPr'); sz = OxmlElement('w:sz'); sz.set(qn('w:val'), '2'); rpr.append(sz); ppr.append(rpr); tail.append(ppr)
    tbl_el.addnext(tail)
    return tail


def heading_list(doc):
    out = []
    for p in doc.paragraphs:
        if p.style.name in ('Heading 1', 'Heading 2'):
            out.append((1 if p.style.name == 'Heading 1' else 2, p.text.strip()))
    return out


def build_toc(doc, after_el, entries, pages):
    """TOC field with a cached result (so it shows correctly without updating; Word can refresh it)."""
    paras = []
    title = OxmlElement('w:p')
    pPr = OxmlElement('w:pPr')
    pb = OxmlElement('w:pageBreakBefore'); pPr.append(pb); title.append(pPr)
    r = OxmlElement('w:r'); rPr = OxmlElement('w:rPr')
    for tag, val in (('w:b', None), ('w:color', NAVY), ('w:sz', '44')):
        e = OxmlElement(tag)
        if val: e.set(qn('w:val'), val)
        rPr.append(e)
    r.append(rPr); t = OxmlElement('w:t'); t.text = 'Contents'; r.append(t); title.append(r)
    after_el.addnext(title)
    prev = title
    n = len(entries)
    for i, (lvl, text) in enumerate(entries):
        p = OxmlElement('w:p')
        pPr = OxmlElement('w:pPr'); ps = OxmlElement('w:pStyle'); ps.set(qn('w:val'), 'TOC%d' % lvl); pPr.append(ps)
        tabs = OxmlElement('w:tabs'); tab = OxmlElement('w:tab')
        tab.set(qn('w:val'), 'right'); tab.set(qn('w:leader'), 'dot'); tab.set(qn('w:pos'), str(int(17.0 / 2.54 * 1440)))
        tabs.append(tab); pPr.append(tabs); p.append(pPr)

        def run(child=None, text=None):
            r = OxmlElement('w:r')
            if child is not None: r.append(child)
            if text is not None:
                t = OxmlElement('w:t'); t.set(qn('xml:space'), 'preserve'); t.text = text; r.append(t)
            return r

        def fc(kind):
            e = OxmlElement('w:fldChar'); e.set(qn('w:fldCharType'), kind); return e
        if i == 0:
            p.append(run(fc('begin')))
            it = OxmlElement('w:instrText'); it.set(qn('xml:space'), 'preserve'); it.text = ' TOC \\o "1-2" \\h \\z \\u '
            p.append(run(it)); p.append(run(fc('separate')))
        p.append(run(text=text))
        tabr = OxmlElement('w:r'); tabr.append(OxmlElement('w:tab')); p.append(tabr)
        p.append(run(text=str(pages.get(text, ''))))
        if i == n - 1:
            p.append(run(fc('end')))
        prev.addnext(p); prev = p
    return prev


def post_process(raw, out, pages):
    doc = Document(raw)
    sec = doc.sections[0]
    sec.different_first_page_header_footer = True
    # footer: page / total (not on the cover)
    fp = sec.footer.paragraphs[0]; fp.text = ''
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_run(fp, '', 8.5)
    add_field(fp, 'PAGE', '1'); add_run(fp, ' / ', 8.5, color='666666'); add_field(fp, 'NUMPAGES', '1')
    for r in fp.runs:
        r.font.size = Pt(8.5); r.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
    for t in doc.tables:
        fix_table(t)
    # appendices that share a page with their neighbours
    cont = {'Appendix B', 'Appendix D', 'Appendix F', 'Appendix G', 'Appendix H', 'Appendix I'}
    for p in doc.paragraphs:
        if p.style.name == 'Heading 1' and any(p.text.startswith(c + ' ') for c in cont):
            p.paragraph_format.page_break_before = False
            p.paragraph_format.space_before = Pt(22)
    for p in doc.paragraphs:
        if p.style.name == 'Part Title':
            p.paragraph_format.page_break_before = True; p.paragraph_format.space_before = Cm(8)
    # figures: keep centred, avoid overflow
    for sh in doc.inline_shapes:
        if sh.width > Cm(17.0):
            ratio = Cm(17.0) / sh.width; sh.width = Cm(17.0); sh.height = int(sh.height * ratio)
    tail = build_cover(doc)
    entries = heading_list(doc)
    build_toc(doc, tail, entries, pages)
    normalise_xml(doc.element)
    normalise_xml(doc.styles.element)
    for s in doc.sections:
        normalise_xml(s.footer._element)
    doc.core_properties.title = TITLE
    doc.core_properties.author = 'yehiadaebes'
    doc.core_properties.subject = 'Reverse engineering and modding of NFS Porsche Unleashed'
    doc.save(out)
    return entries


def to_pdf(docx, outdir):
    subprocess.check_call(['soffice', '--headless', '--convert-to', 'pdf', '--outdir', outdir, docx],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return os.path.join(outdir, os.path.splitext(os.path.basename(docx))[0] + '.pdf')


def find_pages(pdf, entries):
    """Page number of each heading: the first page (after the contents) whose text has the heading as a line."""
    try:
        txt = subprocess.check_output(['pdftotext', '-layout', pdf, '-'], stderr=subprocess.DEVNULL).decode('utf-8', 'replace')
    except Exception:
        return {}
    pages = txt.split('\f')
    norm = lambda s: re.sub(r'\s+', ' ', s).strip()
    # contents pages: the ones that contain many dot leaders
    start = 0
    for i, pg in enumerate(pages):
        if 'Contents' in pg and pg.count('.....') > 5:
            start = i
    while start + 1 < len(pages) and pages[start + 1].count('.....') > 5:
        start += 1
    found = {}; cur = start + 1
    for lvl, text in entries:
        key = norm(text)
        for i in range(cur, len(pages)):
            lines = [norm(l) for l in pages[i].splitlines()]
            if any(l == key or (len(key) > 40 and l.startswith(key[:40])) for l in lines):
                found[text] = i + 1; cur = i; break
    return found


def main():
    body = read_chapters()
    github_markdown(body)
    tmp = tempfile.mkdtemp(prefix='nfspaper_')
    ref = os.path.join(tmp, 'reference.docx'); make_reference(ref)
    src = os.path.join(tmp, 'paper.md'); open(src, 'w', encoding='utf-8').write(pandoc_source(body))
    raw = os.path.join(tmp, 'raw.docx')
    subprocess.check_call(['pandoc', src, '-f', 'markdown+pipe_tables+fenced_code_blocks+implicit_figures+link_attributes+fenced_divs+strikeout',
                           '-t', 'docx', '--reference-doc', ref, '--resource-path', D, '-o', raw])
    out = D + '/paper.docx'
    entries = post_process(raw, out, {})            # pass 1: contents without page numbers
    pdf = to_pdf(out, tmp)
    pages = find_pages(pdf, entries)
    entries = post_process(raw, out, pages)         # pass 2: with page numbers (same line count, same layout)
    pdf = to_pdf(out, D)
    missing = [t for _, t in entries if t not in pages]
    print('built paper.docx, paper.pdf, paper.md; headings without a page number: %d' % len(missing))
    for t in missing[:10]:
        print('   ', t)


if __name__ == '__main__':
    main()
