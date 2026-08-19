#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成五年级上册语文教案 Word 文档。"""

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls
from docx.shared import Cm, Pt, RGBColor, Twips, Emu
from docx.table import _Cell


# 配色（贴近示例图：深棕字、浅灰表头、米色内容区）
BROWN = RGBColor(0x5C, 0x3A, 0x21)
BROWN_HEX = "5C3A21"
HEADER_BG = "D8D3C8"
CONTENT_BG = "F6F0E4"
TITLE_BG = "8B5A2B"
TITLE_FG = "FFFFFF"
ACCENT_BG = "EFE6D6"
PROCESS_HEADER_BG = "C9B99A"
BORDER_COLOR = "C4B49A"
GOLD = "B8956A"

FONT_SONG = "宋体"
FONT_HEI = "黑体"
FONT_KAI = "楷体"
FONT_YAHEI = "微软雅黑"


def set_run_font(run, name_cn, size_pt, bold=False, color=BROWN, name_en="Times New Roman"):
    run.bold = bold
    run.font.size = Pt(size_pt)
    run.font.color.rgb = color
    run.font.name = name_en
    r = run._element
    rPr = r.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    rFonts.set(qn("w:ascii"), name_en)
    rFonts.set(qn("w:hAnsi"), name_en)
    rFonts.set(qn("w:eastAsia"), name_cn)
    rFonts.set(qn("w:cs"), name_en)


def set_cell_shading(cell, fill_hex):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    for child in list(tcPr):
        if child.tag == qn("w:shd"):
            tcPr.remove(child)
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{fill_hex}"/>')
    tcPr.append(shd)


def set_cell_borders(cell, color=BORDER_COLOR, sz="8"):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    for child in list(tcPr):
        if child.tag == qn("w:tcBorders"):
            tcPr.remove(child)
    borders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), sz)
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        borders.append(el)
    tcPr.append(borders)


def set_cell_margins(cell, top=80, bottom=80, left=100, right=100):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    for child in list(tcPr):
        if child.tag == qn("w:tcMar"):
            tcPr.remove(child)
    tcMar = OxmlElement("w:tcMar")
    for m, val in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_cell_valign(cell, valign="center"):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    for child in list(tcPr):
        if child.tag == qn("w:vAlign"):
            tcPr.remove(child)
    vAlign = OxmlElement("w:vAlign")
    vAlign.set(qn("w:val"), valign)
    tcPr.append(vAlign)


def set_table_fixed(table):
    tbl = table._tbl
    tblPr = tbl.tblPr
    if tblPr is None:
        tblPr = OxmlElement("w:tblPr")
        tbl.insert(0, tblPr)
    for child in list(tblPr):
        if child.tag == qn("w:tblW"):
            tblPr.remove(child)
        if child.tag == qn("w:tblLayout"):
            tblPr.remove(child)
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:w"), "5000")
    tblW.set(qn("w:type"), "pct")
    tblPr.append(tblW)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    tblPr_jc = OxmlElement("w:jc")
    tblPr_jc.set(qn("w:val"), "center")
    tblPr.append(tblPr_jc)


def prevent_row_split(row):
    tr = row._tr
    trPr = tr.get_or_add_trPr()
    cant = OxmlElement("w:cantSplit")
    trPr.append(cant)


def clear_cell(cell):
    for p in list(cell.paragraphs):
        p._element.getparent().remove(p._element)


def add_para(cell, text, *, font=FONT_SONG, size=10.5, bold=False, align="left", space_after=40, space_before=0, first_line=None, color=BROWN):
    p = cell.add_paragraph()
    p.alignment = {
        "left": WD_ALIGN_PARAGRAPH.LEFT,
        "center": WD_ALIGN_PARAGRAPH.CENTER,
        "right": WD_ALIGN_PARAGRAPH.RIGHT,
        "justify": WD_ALIGN_PARAGRAPH.JUSTIFY,
    }[align]
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after / 20.0) if space_after > 20 else Pt(2)
    # space_after passed in twips-like small numbers; use points instead
    pf.space_after = Pt(space_after / 20.0) if False else Pt(1.5)
    pf.line_spacing = 1.28
    if first_line:
        pf.first_line_indent = Cm(first_line)
    run = p.add_run(text)
    set_run_font(run, font, size, bold=bold, color=color)
    return p


def _empty_paragraph(p):
    for child in list(p._p):
        if child.tag == qn("w:r"):
            p._p.remove(child)


def write_lines(cell, lines, *, font=FONT_SONG, size=10.5, bold=False, align="left"):
    """lines: str or list of str. First paragraph already exists in cell — reuse it."""
    if isinstance(lines, str):
        lines = [lines]
    existing = cell.paragraphs
    first = True
    for line in lines:
        if first and existing:
            p = existing[0]
            _empty_paragraph(p)
            first = False
        else:
            p = cell.add_paragraph()
        p.alignment = {
            "left": WD_ALIGN_PARAGRAPH.LEFT,
            "center": WD_ALIGN_PARAGRAPH.CENTER,
            "justify": WD_ALIGN_PARAGRAPH.JUSTIFY,
        }.get(align, WD_ALIGN_PARAGRAPH.LEFT)
        pf = p.paragraph_format
        pf.space_before = Pt(1)
        pf.space_after = Pt(2)
        pf.line_spacing = 1.3
        run = p.add_run(line)
        set_run_font(run, font, size, bold=bold, color=BROWN)


def shade_and_border(cell, fill):
    set_cell_shading(cell, fill)
    set_cell_borders(cell)
    set_cell_margins(cell, top=90, bottom=90, left=110, right=110)
    set_cell_valign(cell, "center")


def add_banner(doc, text):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_fixed(table)
    cell = table.cell(0, 0)
    shade_and_border(cell, TITLE_BG)
    set_cell_margins(cell, top=60, bottom=60, left=80, right=80)
    write_lines(cell, text, font=FONT_HEI, size=14, bold=True, align="center")
    # override color to white
    for p in cell.paragraphs:
        for r in p.runs:
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    spacer(doc, 6)


def spacer(doc, pt=8):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    run = p.add_run("")
    set_run_font(run, FONT_SONG, pt)


def add_heading_bar(doc, text, fill=TITLE_BG):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_fixed(table)
    cell = table.cell(0, 0)
    shade_and_border(cell, fill)
    write_lines(cell, text, font=FONT_HEI, size=12, bold=True, align="center")
    for p in cell.paragraphs:
        for r in p.runs:
            if fill == TITLE_BG:
                r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    spacer(doc, 4)


def add_kv_table(doc, rows):
    """两列表：左栏项目名称，右栏具体内容。rows: [(label, content_or_list), ...]"""
    table = doc.add_table(rows=len(rows), cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_fixed(table)
    table.columns[0].width = Cm(3.6)
    table.columns[1].width = Cm(13.0)
    for i, (label, content) in enumerate(rows):
        left, right = table.cell(i, 0), table.cell(i, 1)
        shade_and_border(left, HEADER_BG)
        shade_and_border(right, CONTENT_BG)
        write_lines(left, label, font=FONT_HEI, size=11, bold=True, align="center")
        write_lines(right, content, font=FONT_SONG, size=10.5, align="left")
        prevent_row_split(table.rows[i])
        # 左栏宽度
        left.width = Cm(3.6)
        right.width = Cm(13.0)
    spacer(doc, 8)


def add_process_table(doc, items):
    """三列教学过程。items: list of (teacher, student, intent) each can be str or list."""
    table = doc.add_table(rows=1 + len(items), cols=3)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_fixed(table)
    headers = ["教师活动", "学生活动", "设计意图"]
    widths = [Cm(6.0), Cm(5.4), Cm(5.2)]
    for j, h in enumerate(headers):
        cell = table.cell(0, j)
        shade_and_border(cell, PROCESS_HEADER_BG)
        write_lines(cell, h, font=FONT_HEI, size=11, bold=True, align="center")
        cell.width = widths[j]
    for i, (teacher, student, intent) in enumerate(items, start=1):
        values = [teacher, student, intent]
        fills = [CONTENT_BG, "FBF7EE", ACCENT_BG]
        for j, val in enumerate(values):
            cell = table.cell(i, j)
            shade_and_border(cell, fills[j])
            set_cell_valign(cell, "top")
            write_lines(cell, val, font=FONT_SONG, size=10, align="left")
            cell.width = widths[j]
        prevent_row_split(table.rows[i])
    spacer(doc, 8)


def add_board_table(doc, title, lines):
    table = doc.add_table(rows=2, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_fixed(table)
    h = table.cell(0, 0)
    shade_and_border(h, PROCESS_HEADER_BG)
    write_lines(h, title, font=FONT_HEI, size=11, bold=True, align="center")
    body = table.cell(1, 0)
    shade_and_border(body, CONTENT_BG)
    write_lines(body, lines, font=FONT_KAI, size=12, align="center")
    spacer(doc, 8)


def add_body_paragraph(doc, text, *, font=FONT_SONG, size=10.5, bold=False, align="left", first=True):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY if align == "justify" else WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.space_before = Pt(2)
    pf.space_after = Pt(4)
    pf.line_spacing = 1.35
    if first:
        pf.first_line_indent = Cm(0.74)
    run = p.add_run(text)
    set_run_font(run, font, size, bold=bold, color=BROWN)
    return p


def add_section_title(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(6)
    run = p.add_run(text)
    set_run_font(run, FONT_HEI, 14, bold=True, color=BROWN)


def set_doc_defaults(doc):
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(1.8)
    section.right_margin = Cm(1.8)
    section.top_margin = Cm(1.8)
    section.bottom_margin = Cm(1.8)
    section.header_distance = Cm(1.0)
    section.footer_distance = Cm(1.0)

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = BROWN
    rPr = normal.element.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    rFonts.set(qn("w:eastAsia"), FONT_SONG)
    rFonts.set(qn("w:ascii"), "Times New Roman")
    rFonts.set(qn("w:hAnsi"), "Times New Roman")
    pf = normal.paragraph_format
    pf.line_spacing = 1.3

    # 页眉
    header = section.header
    header.is_linked_to_previous = False
    hp = header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = hp.add_run("小学语文五年级上册 · 教学设计")
    set_run_font(run, FONT_KAI, 9, color=RGBColor(0x8B, 0x5A, 0x2B))
    # 页眉下划线
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), GOLD)
    pBdr.append(bottom)
    hp._p.get_or_add_pPr().append(pBdr)

    footer = section.footer
    footer.is_linked_to_previous = False
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = fp.add_run("精读课文 2 课时　·　略读课文 1 课时　　")
    set_run_font(run, FONT_SONG, 9, color=RGBColor(0x8B, 0x5A, 0x2B))
    # 页码域
    run2 = fp.add_run("第 ")
    set_run_font(run2, FONT_SONG, 9, color=RGBColor(0x8B, 0x5A, 0x2B))
    add_page_number(fp)
    run3 = fp.add_run(" 页")
    set_run_font(run3, FONT_SONG, 9, color=RGBColor(0x8B, 0x5A, 0x2B))


def add_page_number(paragraph):
    run = paragraph.add_run()
    set_run_font(run, FONT_SONG, 9, color=RGBColor(0x8B, 0x5A, 0x2B))
    fldChar1 = OxmlElement("w:fldChar")
    fldChar1.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fldChar2 = OxmlElement("w:fldChar")
    fldChar2.set(qn("w:fldCharType"), "end")
    run._r.append(fldChar1)
    run._r.append(instr)
    run._r.append(fldChar2)


def add_cover(doc):
    for _ in range(3):
        spacer(doc, 12)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("小学语文")
    set_run_font(r, FONT_HEI, 18, bold=True, color=BROWN)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("五年级上册　教学设计")
    set_run_font(r, FONT_HEI, 26, bold=True, color=BROWN)

    spacer(doc, 8)
    # 装饰线
    line = doc.add_table(rows=1, cols=1)
    set_table_fixed(line)
    c = line.cell(0, 0)
    set_cell_shading(c, TITLE_BG)
    set_cell_borders(c, TITLE_BG, "4")
    set_cell_margins(c, 20, 20, 40, 40)
    write_lines(c, "精读课文两个课时　·　略读课文一个课时", font=FONT_KAI, size=12, align="center")
    for para in c.paragraphs:
        for run in para.runs:
            run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    spacer(doc, 16)
    info = [
        ("教材版本", "语文S版　义务教育课程标准实验教科书　五年级上册"),
        ("所属单元", "第二单元　人与自然"),
        ("精读课文", "第7课　《海上日出》（巴金）　　2课时"),
        ("略读课文", "第10课　《我家门前的海》（张岐）　　1课时"),
        ("课时安排", "共计 3 课时（精读2课时 + 略读1课时）"),
        ("课型说明", "精读课重在品词析句、理清顺序、积累背诵；略读课重在迁移方法、自主阅读。"),
    ]
    add_kv_table(doc, [(a, b) for a, b in info])

    add_body_paragraph(
        doc,
        "说明：本教案版式依照示例图编制——上方用两列表呈现教学目标、教学重点、教学难点、教学方法及手段；中段“教学过程”采用“教师活动 / 学生活动 / 设计意图”三列表；文末附板书设计。精读课文按两课时展开，略读课文按一课时独立成篇，便于直接用于备课与课堂实施。",
        first=True,
        align="justify",
    )
    doc.add_page_break()


def build_haishang():
    """精读《海上日出》"""
    overview_rows = [
        (
            "教学目标",
            [
                "1. 认识“扩、荷”等4个生字，正确读好多音字“荷”（hè）；会写“刹、镶”等9个字，正确读写“清静、扩大、范围、努力、刹那、灿烂、镶嵌”等词语。",
                "2. 有感情地朗读课文，背诵第2、3自然段。",
                "3. 探究并理清作者描写日出景色的顺序，感受海上日出的壮美，体会作者对自然奇观的赞美之情。",
            ],
        ),
        (
            "教学重点",
            [
                "1. 感受海上日出宏伟、壮观的景象。",
                "2. 理清并跟随景物变化的顺序，体会作者细致观察、有序描写的方法。",
            ],
        ),
        (
            "教学难点",
            [
                "理解文中描写太阳升起过程的动态动词和短语。",
                "示例：“负着重荷”“努力上升”，以及“冲破”“跳出”等词语所表现的力量感与画面感。",
            ],
        ),
        (
            "教学方法及手段",
            [
                "情境朗读法：沉浸式朗读，感受日出由静到动、由弱到强的氛围。",
                "图文对照法：借助图片对照文字，理解颜色、光亮、位置的变化。",
                "多媒体辅助：播放海上日出影像，帮助学生建立直观表象。",
            ],
        ),
        (
            "课时安排",
            "第一课时：识字写字，整体感知，精读晴天日出（第2、3自然段）并指导背诵。　第二课时：品读有云时的日出（第4、5自然段），体会结尾反问，总结写景方法并迁移运用。",
        ),
    ]
    return overview_rows


def period1_process():
    return [
        (
            [
                "一、图片导入，揭示课题",
                "1. 出示海上日出图片（或短视频），引导观察：你看到了怎样的天空、海面和太阳？心情如何？",
                "2. 谈话：不同地点的日出各有风味。今天，我们跟随巴金先生，到海上去看一次日出。",
                "3. 板书课题《海上日出》，简介作者：巴金，1927年乘船赴法留学途中写成此文，选自《海行杂记》。",
            ],
            [
                "欣赏海上日出画面，用一两句话交流初步印象。",
                "齐读课题，了解作者及写作背景。",
                "带着“海上的日出会是怎样的奇观”这一问题进入课文。",
            ],
            [
                "以直观画面激发兴趣，营造“身临其境”的学习情境，自然引出课题，降低写景散文的陌生感。",
            ],
        ),
        (
            [
                "二、范读课文，正音悟语",
                "1. 教师范读（或播放课文朗读），要求学生圈画生字新词，标出自然段序号。",
                "2. 重点指导时间类词语的读音与语感：“转眼间”“一刹那”“忽然”“突然”。",
                "3. 出示词语：扩大　重荷　一刹那　镶嵌　灿烂　冲破　跳出",
                "4. 指导多音字“荷”：荷花（hé）／负荷、重荷（hè）。结合“负着重荷”想象画面后再读。",
            ],
            [
                "静听范读，圈出生字新词，把课文读正确、读通顺。",
                "跟读、自由朗读，读准“刹（chà）那”“镶（xiāng）”“荷（hè）”。",
                "开火车读词、同桌互读，交流“转眼间”“一刹那”都表示时间极短。",
            ],
            [
                "扫清字词障碍，抓住表示时间短暂的词语，为后文感受日出变化之快、之奇做好语感铺垫。",
            ],
        ),
        (
            [
                "三、整体感知，理清结构",
                "1. 默读思考：课文写了哪几种天气里的海上日出？",
                "2. 引导划分层次：第1自然段写观看的时间和地点；第2—3自然段写晴天日出；第4—5自然段写有云时的日出；第6自然段抒发感受。",
                "3. 板书：晴天　／　有云（多云、黑云）",
            ],
            [
                "默读课文，给自然段标号，尝试分段并概括段意。",
                "交流：晴朗天气、天边有云（云层不厚／黑云很厚）两种情况下的日出。",
                "用“总—分—总”的思路说课文主要内容。",
            ],
            [
                "从整体上把握课文脉络，明确“晴天”与“有云”两条描写线索，为精读第2、3自然段定向。",
            ],
        ),
        (
            [
                "四、精读第2、3自然段（晴天）——抓颜色、光亮、位置",
                "1. 导学：默读第2、3自然段，找出描写日出前、日出时、日出后的句子。",
                "2. 第2自然段（日出前）：抓住“浅蓝→红霞”，体会颜色与光亮的变化；指导读好“转眼间”（稍快）和“慢慢地”（稍慢）。",
                "3. 第3自然段（日出时、日出后）：",
                "   · 颜色：红是真红 → 红得非常可爱 → 深红",
                "   · 光亮：却没有亮光 → 夺目的亮光 → 云片有了光彩",
                "   · 位置：小半边脸 → 努力上升 → 冲破云霞 → 跳出海面",
                "4. 聚焦动态动词：圈画“负、升、冲、跳”，体会拟人写法，想象太阳“负着重荷”时的吃力与“跳出”时的痛快。",
                "5. 图文对照：出示对应画面，让学生把词句“贴”到图上。",
            ],
            [
                "圈画关键词：“红是真红”“深红”“夺目的亮光”“小半边脸”等。",
                "小组交流：作者是按怎样的顺序把日出写清楚的？",
                "对比朗读原句与删去“负着重荷”“一步一步”后的句子，说说哪句更好、为什么。",
                "有感情地朗读第2、3自然段，尝试当堂背诵。",
            ],
            [
                "抓住关键词句，从颜色、光亮、位置三方面体会作者用词准确、观察细致；突破“负着重荷”“努力上升”等动态描写这一难点。",
            ],
        ),
        (
            [
                "五、指导写字，当堂练习",
                "1. 出示会写字：扩、范、努、刹、烂、替、镶、紫、仅。",
                "2. 重点指导：“镶”——左窄右宽，右上两个“口”写小，横画间距匀称；“紫”——上部“此”写扁，下部勿多撇；“刹”——左宽右窄，左下是“朩”。",
                "3. 巡视点评，展示优秀书写。",
            ],
            [
                "观察范字，交流间架结构。",
                "在田字格中认真书写，同桌互查。",
            ],
            [
                "把识字写字落到实处，攻克笔画繁多、易错的“镶、紫、刹”。",
            ],
        ),
        (
            [
                "六、课堂小结，布置作业",
                "1. 小结：这节课我们跟着巴金先生，看清了晴天海上日出“前—时—后”的变化顺序。",
                "2. 预告：有云时的日出又是怎样的奇观？下节课继续学习。",
                "3. 作业：①抄写词语；②有感情朗读课文，背诵第2、3自然段；③向家人口述晴天日出的过程。",
            ],
            [
                "用“日出前……日出时……日出后……”的句式口头复述晴天日出。",
                "记录作业要求。",
            ],
            [
                "及时巩固背诵与表达，把课堂所得延伸到课后观察与讲述。",
            ],
        ),
    ]


def period2_process():
    return [
        (
            [
                "一、复习导入，进入新知",
                "1. 听写：清静、扩大、范围、努力、刹那、夺目、灿烂、不仅。",
                "2. 请学生对照板书，用自己的话复述晴天日出的过程。",
                "3. 过渡：晴天的日出已经如此壮观，有云时又会怎样？打开课文第4、5自然段。",
            ],
            [
                "听写重点词语并互批。",
                "根据“浅蓝→红霞”“小半边脸→圆东西”“夺目的亮光”等提示复述。",
            ],
            [
                "以听写和复述检测上一课时的落实情况，自然过渡到有云时的日出。",
            ],
        ),
        (
            [
                "二、学习第4自然段（多云）",
                "1. 默读：这时太阳到了哪里？人们看见的是什么？",
                "2. 抓住“走进云堆”“一片灿烂的亮光”“分辨不出哪里是水，哪里是天”。",
                "3. 出示多云日出图片，引导学生用自己的话说说景象。",
            ],
            [
                "默读圈画，交流：太阳躲进云里，眼前只剩一片灿烂的亮光。",
                "想象并描述：水天一色、金光铺海的画面。",
                "有感情朗读第4自然段。",
            ],
            [
                "抓住“灿烂的亮光”体会多云时“不见其形、只见其光”的独特之美。",
            ],
        ),
        (
            [
                "三、学习第5自然段（黑云）——品“镶、冲、染”",
                "1. 比较第4、5自然段：云更厚了，太阳被挡住，还能看见日出吗？",
                "2. 品读：太阳在黑云里放射光芒，透过重围，替黑云镶了一道发光的金边；后来慢慢冲出重围，把黑云染成紫色或红色。",
                "3. 图文对照理解“镶”：光芒加在云的边缘，像给黑云嵌上金边。",
                "4. 追问：太阳冲出后，还有什么也变得光亮了？（不仅是太阳、云和海水，连“我”自己也成了光亮的了。）体会人与景的融合。",
                "5. 指导朗读：读出由受阻到突围的力量感和喜悦感。",
            ],
            [
                "圈画“镶、冲、染、透”等动词，说说这些词好在哪里。",
                "想象“金边—紫色—红色”的色彩变化，交流自己的感受。",
                "小组合作：用“先……再……最后……”口述黑云日出的过程。",
            ],
            [
                "突破动态动词这一难点，体会用词精妙；感受太阳冲出重围的力量，为理解“伟大的奇观”蓄势。",
            ],
        ),
        (
            [
                "四、学习第6自然段，体会赞美之情",
                "1. 出示：“这不是很伟大的奇观么？”",
                "2. 辨识反问句，改成陈述句、感叹句，比较语气。",
                "3. 回扣全文：晴天的跃出、多云的灿烂、黑云的突围，都指向“奇观”。",
                "4. 齐读结尾，升华对大自然的热爱与赞美。",
            ],
            [
                "把反问句改为“这是伟大的奇观。”“这真是伟大的奇观呀！”并比较表达效果。",
                "联系全文说说：奇在哪里？（变化有序、力量巨大、色彩神奇）",
                "有感情齐读第6自然段。",
            ],
            [
                "借助句式比较体会反问的强调作用，把景物描写与情感表达统一起来。",
            ],
        ),
        (
            [
                "五、总结写景方法，迁移运用",
                "1. 引导学生归纳：按变化顺序写；抓颜色、光亮、位置；用准确动词和拟人；融入情感。",
                "2. 小练笔（选做其一）：",
                "   · 观察日出、日落或风雨将至的天空，按“前—时—后”写一段话；",
                "   · 仿照“负着重荷……冲破……跳出”，写一种事物努力变化的过程。",
                "3. 推荐阅读：德富芦花《大海日出》，比较不同作家笔下的日出。",
            ],
            [
                "小组讨论并汇报“把景物写生动”的方法。",
                "当堂口头交流小练笔思路，课后完成书面练习。",
            ],
            [
                "由读到写，落实“按景物变化顺序描写”的语文要素，学以致用。",
            ],
        ),
        (
            [
                "六、课堂小结与作业",
                "1. 小结：巴金用质朴而准确的语言，把海上日出写成了“伟大的奇观”。观察有序、用词传神、情感真挚，是我们要学习的。",
                "2. 作业：①背诵第2、3自然段（检测）；②完成小练笔；③向家人讲述有云时的日出。",
            ],
            [
                "回顾板书，齐读课题与中心句。",
                "明确并记录作业。",
            ],
            [
                "收束全课，强化情感与方法的双线收获。",
            ],
        ),
    ]


def luedu_overview():
    return [
        (
            "教学目标",
            [
                "1. 认识“怯、藻、驰、骏、愈”等生字，正确朗读“羞怯、海藻、飞驰、骏马、愈来愈美、应接不暇”等词语。",
                "2. 运用精读课获得的方法默读课文，了解“我家门前的海”在“我”眼中的样子，体会作者对大海的热爱。",
                "3. 发现课文大量运用比喻、拟人的写法，能用“大海像……像……像……”概括主要内容。",
            ],
        ),
        (
            "教学重点",
            [
                "了解“我家门前的海”被比作多变的脸、牧场和画的原因，体会字里行间的情感。",
            ],
        ),
        (
            "教学难点",
            [
                "理解比喻、拟人等修辞在文中的表达效果；读懂“岛上人，都是画中人。岛上人，又都是画师”等含义较深的句子。",
            ],
        ),
        (
            "教学方法及手段",
            [
                "以读代讲法：略读课以学生自读、交流为主，教师只在疑难处点拨。",
                "图文对照法：用海面、渔场、海岛生活画面帮助学生具象化比喻。",
                "迁移运用法：把《海上日出》中“抓顺序、抓关键词、想象画面”的方法带到本课。",
            ],
        ),
        (
            "课时安排",
            "略读课文，安排 1 课时。重在自主阅读、迁移方法，不求面面俱到。",
        ),
    ]


def luedu_process():
    return [
        (
            [
                "一、回顾导入，明确略读任务",
                "1. 谈话：上两节课，我们跟着巴金看了海上日出的“伟大奇观”。同是写海，渔家孩子眼中的海又是什么样的？",
                "2. 出示学习任务单：",
                "   ① 认读生字新词，把课文读通；",
                "   ② 默读思考：我家门前的海像什么？为什么是这样？",
                "   ③ 体会作者对海的感情。",
                "3. 强调：略读课以你们自己读、自己想、自己交流为主，老师只做导游。",
            ],
            [
                "齐读课题《我家门前的海》，明确本课是略读课文。",
                "浏览学习任务单，带着问题进入自学。",
            ],
            [
                "用精读课文作钩子，激活已有经验；一开始就明确略读课“自主、迁移”的定位。",
            ],
        ),
        (
            [
                "二、自读课文，扫清障碍",
                "1. 出示词语：羞怯　海藻　飞驰　骏马　愈来愈美　惺忪　姗姗　应接不暇　安恬",
                "2. 提示：带拼音的字多读几遍；长句注意停顿。",
                "3. 巡视，相机正音（怯 qiè、藻 zǎo、骏 jùn）。",
            ],
            [
                "借助拼音认读生字，画出词语再读。",
                "出声把课文读正确，难懂处画“？”。",
            ],
            [
                "落实字词，保证略读课“读得下去”，为自主解疑做准备。",
            ],
        ),
        (
            [
                "三、默读梳理，概括“海像什么”",
                "1. 出示句式：在渔家孩子的眼里，大海像________，像________，像________。",
                "2. 引导学生按部分概括：多变的脸、牧场、画。",
                "3. 点拨：这是作者观察和想象之后打的比方，和《海上日出》按时间顺序写景不同，本文按“海的不同样貌”组材。",
            ],
            [
                "默读全文，完成句式填空。",
                "交流三段主要内容，标出相应段落。",
            ],
            [
                "用一个句式提纲挈领，帮助学生迅速抓住文章结构，体现略读“观其大略”。",
            ],
        ),
        (
            [
                "四、合作研读，体会比喻与感情",
                "1. “多变的脸”：宁静安恬、慈祥温柔、严肃冷峻——作者为什么都喜欢？",
                "2. “牧场”：望不透的绿草、开不败的白花各指什么？为什么说放牧着今日的欢欣、明日的希冀？",
                "3. “画”：怎样理解“岛上人，都是画中人。岛上人，又都是画师”？",
                "4. 方法提示：可查词典、联系上下文、边读边想象画面——这正是精读课用过的方法。",
            ],
            [
                "小组选择一个部分深入交流，推选代表汇报。",
                "用想象法理解难句：岛上人做什么，画上就有什么，所以既是画中人，又是画师。",
                "有感情地朗读自己最喜欢的几句话。",
            ],
            [
                "把精读所得迁移到略读实践；在重点句上点拨修辞与情感，而不逐句串讲。",
            ],
        ),
        (
            [
                "五、对比两篇写海文章，升华认识",
                "1. 引导比较《海上日出》与《我家门前的海》：观察角度、描写顺序、修辞、情感有何异同？",
                "2. 小结：同一片海，巴金看见的是日出的力量与奇观，张岐看见的是家园、生计与亲情。观察不同，笔下的海便不同。",
                "3. 鼓励：课后也可以写写“我眼中的海／山／田野”。",
            ],
            [
                "完成简单对比表：顺序／比喻／情感。",
                "交流：我更喜欢哪一篇，为什么？",
            ],
            [
                "单元内两篇写海文章互为参照，深化“人与自然”主题，指向独立阅读与表达。",
            ],
        ),
        (
            [
                "六、积累语言，布置作业",
                "1. 词语采集：晶莹、涟漪、安恬、应接不暇、飞驰……鼓励继续从文中摘抄。",
                "2. 作业：①有感情朗读全文；②摘抄3—5个比喻句；③选做：仿写“在我眼里，_______像_______”。",
            ],
            [
                "朗读、摘抄喜欢的句段。",
                "记录作业。",
            ],
            [
                "略读课同样重视语言积累，为单元习作储备句式与意象。",
            ],
        ),
    ]


def add_homework_note(doc, items):
    add_heading_bar(doc, "作业设计", fill=PROCESS_HEADER_BG)
    for p in doc.tables[-1].cell(0, 0).paragraphs:
        for r in p.runs:
            r.font.color.rgb = BROWN
    add_kv_table(doc, items)


def build():
    doc = Document()
    set_doc_defaults(doc)
    add_cover(doc)

    # ========== 精读总述 ==========
    add_banner(doc, "精读课文　第7课　《海上日出》")
    add_section_title(doc, "一、教材简析")
    add_body_paragraph(
        doc,
        "《海上日出》是巴金的散文名篇，描绘作者在船上观看日出的过程。课文先点明时间、地点，再分别描写晴朗天气和有云天气里的日出，最后用反问句赞叹“这不是很伟大的奇观么”。晴天部分按日出前、日出时、日出后的顺序，从颜色、光亮、位置写出太阳升起的动态；有云部分则突出“镶、冲、染”等动词，表现太阳冲出重围的力量。语言朴素、观察精细，是训练“按景物变化顺序描写”的典型课文。",
        align="justify",
    )
    add_body_paragraph(
        doc,
        "本课安排两个课时：第一课时扫清字词、理清结构，精读晴天日出并落实背诵；第二课时品读有云时的奇观，体会情感，总结并迁移写景方法。",
        align="justify",
    )

    add_heading_bar(doc, "教学目标　·　教学重点　·　教学难点　·　教学方法及手段")
    add_kv_table(doc, build_haishang())

    # ========== 第一课时 ==========
    add_banner(doc, "第一课时（精读）　晴天日出：理顺序　品动词　能背诵")
    add_kv_table(
        doc,
        [
            ("课时目标", [
                "1. 认识“扩、荷”等4个生字，读准多音字“荷”（hè）；会写“刹、镶”等9个字。",
                "2. 正确、流利、有感情地朗读课文，整体把握主要内容。",
                "3. 精读第2、3自然段，理清晴天日出“前—时—后”的顺序，感受壮观景象，初步背诵。",
            ]),
            ("教学准备", "海上日出图片／视频、课文朗读音频、生字词课件、田字格书写演示。"),
        ],
    )
    add_heading_bar(doc, "教　学　过　程")
    add_process_table(doc, period1_process())
    add_board_table(
        doc,
        "板书设计（第一课时）　7　海上日出（晴天）",
        [
            "7　海上日出（晴天）",
            "",
            "日出前：浅蓝　→　红霞",
            "",
            "日出时：小半边脸　→　圆东西",
            "　　　　（负、升、冲、跳）",
            "",
            "日出后：夺目的亮光",
        ],
    )

    # ========== 第二课时 ==========
    add_banner(doc, "第二课时（精读）　有云日出：品“镶冲染”　悟奇观　学写法")
    add_kv_table(
        doc,
        [
            ("课时目标", [
                "1. 能说出有云时（多云、黑云）海上日出的景象。",
                "2. 抓住“镶、冲、染”等关键词句，感受日出的壮观、神奇，体会作者的喜爱与赞美。",
                "3. 归纳按变化顺序写景、用准确动词和拟人表情达意的方法，尝试口头或书面迁移。",
            ]),
            ("教学准备", "多云／黑云日出图片、反问句比较课件、小练笔提示卡。"),
        ],
    )
    add_heading_bar(doc, "教　学　过　程")
    add_process_table(doc, period2_process())
    add_board_table(
        doc,
        "板书设计（第二课时）　海上日出（有云）",
        [
            "海上日出（有云）　巴金",
            "",
            "多云时：走进云堆　→　一片灿烂的亮光",
            "",
            "黑云时：镶（金边）→　冲（重围）→　染（紫／红）",
            "",
            "结尾：这不是很伟大的奇观么？",
            "　　　（反问　赞美）",
            "",
            "写法：一定顺序　·　准确动词　·　融入情感",
        ],
    )

    add_heading_bar(doc, "精读课文作业与评价提示", fill=PROCESS_HEADER_BG)
    for p in doc.tables[-1].cell(0, 0).paragraphs:
        for r in p.runs:
            r.font.color.rgb = BROWN
    add_kv_table(
        doc,
        [
            ("基础作业", "抄写会写字和词语；正确、流利、有感情地朗读全文；背诵第2、3自然段。"),
            ("发展作业", "向家人讲述晴天、有云两种日出；按“前—时—后”观察一种自然现象，写一段话。"),
            ("评价关注", "能否按顺序复述；能否说出“负、升、冲、跳”“镶、冲、染”的表达效果；背诵是否正确、有语气。"),
        ],
    )

    doc.add_page_break()

    # ========== 略读 ==========
    add_banner(doc, "略读课文　第10课　《我家门前的海》")
    add_section_title(doc, "一、教材简析")
    add_body_paragraph(
        doc,
        "《我家门前的海》是与《海上日出》同属“人与自然”单元的略读课文，选自散文家张岐的《俺家门前的海》。文章以渔家孩子的视角看海，把大海比作多变的脸、海上牧场和家门前的一幅画，将人、海、天融为一体，语言清新，比喻新奇。作为略读课文，教学重在让学生迁移精读课“抓关键词、想象画面、体会感情”的方法，自主读懂内容，不求逐句分析。",
        align="justify",
    )
    add_heading_bar(doc, "教学目标　·　教学重点　·　教学难点　·　教学方法及手段")
    add_kv_table(doc, luedu_overview())

    add_banner(doc, "一课时（略读）　自主阅读　迁移方法　感悟海情")
    add_kv_table(
        doc,
        [
            ("课时目标", [
                "1. 认识本课生字，读通课文。",
                "2. 能用“大海像……像……像……”概括内容，体会作者对海的热爱。",
                "3. 发现比喻、拟人写法，尝试与《海上日出》作简单比较。",
            ]),
            ("教学准备", "学习任务单、海面／渔场／海岛生活图片、两课对比表。"),
        ],
    )
    add_heading_bar(doc, "教　学　过　程")
    add_process_table(doc, luedu_process())
    add_board_table(
        doc,
        "板书设计（略读　一课时）　10*　我家门前的海",
        [
            "10*　我家门前的海　张岐",
            "",
            "大海像　多变的脸　——　安恬／温柔／冷峻",
            "　　像　牧　　场　——　绿草／白花／欢欣与希冀",
            "　　像　一幅　画　——　画中人　又是　画师",
            "",
            "情感：热爱大海　热爱家园",
            "方法迁移：抓比喻　想画面　悟感情",
        ],
    )

    add_heading_bar(doc, "略读课文作业与评价提示", fill=PROCESS_HEADER_BG)
    for p in doc.tables[-1].cell(0, 0).paragraphs:
        for r in p.runs:
            r.font.color.rgb = BROWN
    add_kv_table(
        doc,
        [
            ("基础作业", "有感情朗读全文；摘抄3—5个比喻句或“词语采集”中的词语。"),
            ("发展作业", "仿写：在我眼里，_______像_______。可写海、山、田野或家乡的一处景物。"),
            ("评价关注", "能否抓住“脸、牧场、画”概括内容；能否迁移精读方法解决一两个疑难句；交流时是否有自己的感受。"),
        ],
    )

    add_heading_bar(doc, "单元教学提示")
    add_body_paragraph(
        doc,
        "两篇课文一精读、一略读，都在写海，却路径不同：《海上日出》按时间与天气变化，写出奇观与力量；《我家门前的海》按意象组材，写出家园与深情。教学时宜“精读得法、略读用法”：前两课时把“按顺序观察、用动词写动态、融情于景”学扎实，第三课时放手让学生自己读、自己比、自己说。教师少讲多引，把课堂时间还给学生的默读、圈画与交流。",
        align="justify",
    )

    out = "/workspace/五年级上册语文教案.docx"
    doc.save(out)
    print(out)


if __name__ == "__main__":
    build()
