"""
Generate a Word (.docx) patent analysis report in Chinese, with figures.

Usage:
    python scripts/generate_report.py <analysis.json> <output.docx> [--images-dir <dir>]

Examples:
    python scripts/generate_report.py analysis_data.json report.docx
    python scripts/generate_report.py analysis_data.json report.docx --images-dir patent_figures
"""
import json
import os
import sys
import argparse
from pathlib import Path


def add_figure(doc, image_path, caption=""):
    from docx.shared import Inches, Cm, Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    if not os.path.isfile(image_path):
        doc.add_paragraph(f"（图片未找到: {image_path}）")
        return

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    try:
        run.add_picture(image_path, width=Inches(5.5))
    except Exception:
        run.add_picture(image_path, width=Inches(4.0))

    if caption:
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap_run = cap.add_run(caption)
        cap_run.font.size = Pt(10)
        cap_run.font.italic = True


def create_report(analysis_data, output_path, images_dir=None):
    from docx import Document
    from docx.shared import Inches, Pt, Cm, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.oxml.ns import qn

    doc = Document()

    style = doc.styles["Normal"]
    font = style.font
    font.name = "Times New Roman"
    font.size = Pt(12)
    style.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")

    sections = doc.sections
    for section in sections:
        section.top_margin = Cm(2.54)
        section.bottom_margin = Cm(2.54)
        section.left_margin = Cm(3.18)
        section.right_margin = Cm(3.18)

    # Build a mapping from page number to image path
    page_images = {}
    if images_dir and os.path.isdir(images_dir):
        for fname in sorted(os.listdir(images_dir)):
            if fname.lower().endswith((".jpg", ".jpeg", ".png")):
                m = None
                import re
                m = re.match(r"page_(\d+)", fname)
                if m:
                    page_num = int(m.group(1))
                    page_images[page_num] = os.path.join(images_dir, fname)

    def get_image_for_page(page_num):
        return page_images.get(page_num)

    # === Cover Page ===
    for _ in range(6):
        doc.add_paragraph()

    title_para = doc.add_paragraph()
    title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title_para.add_run("专利分析报告")
    run.bold = True
    run.font.size = Pt(26)
    run.font.color.rgb = RGBColor(0x1A, 0x3C, 0x6E)

    doc.add_paragraph()

    patent_info = analysis_data.get("patent_info", {})

    info_items = [
        ("专利号", patent_info.get("patent_number", "")),
        ("专利标题", patent_info.get("title", "")),
        ("专利权人", patent_info.get("assignee", "")),
        ("发明人", patent_info.get("inventors", "")),
        ("申请日", patent_info.get("filing_date", "")),
        ("公开日", patent_info.get("publication_date", "")),
    ]

    for label, value in info_items:
        if value:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run_label = p.add_run(f"{label}：")
            run_label.bold = True
            run_label.font.size = Pt(12)
            run_value = p.add_run(value)
            run_value.font.size = Pt(12)

    doc.add_page_break()

    # === Table of Contents ===
    doc.add_heading("目录", level=1)
    toc_items = [
        "一、专利基本信息",
        "二、技术背景",
        "三、核心技术问题",
        "四、权利要求分析",
        "五、关键技术方案",
        "六、附图说明",
        "七、技术效果与创新点",
        "八、相似专利对比",
        "九、总结与评价",
    ]
    for item in toc_items:
        p = doc.add_paragraph(item)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.space_before = Pt(6)

    doc.add_page_break()

    # === Helper functions ===
    def add_section_heading(doc, text, level=1):
        return doc.add_heading(text, level=level)

    def add_body_text(doc, text):
        if not text:
            return
        for paragraph_text in text.split("\n"):
            paragraph_text = paragraph_text.strip()
            if not paragraph_text:
                continue
            p = doc.add_paragraph()
            p.paragraph_format.first_line_indent = Cm(0.74)
            p.paragraph_format.line_spacing = Pt(22)
            run = p.add_run(paragraph_text)
            run.font.size = Pt(12)

    def add_figures_for_pages(doc, page_numbers, section_title):
        for pn in page_numbers:
            img_path = get_image_for_page(pn)
            if img_path:
                add_figure(doc, img_path, f"图 {pn}：专利附图第 {pn} 页")
                doc.add_paragraph()

    # === Section 1: Patent Basic Info ===
    add_section_heading(doc, "一、专利基本信息", level=1)

    info_table = doc.add_table(rows=0, cols=2)
    info_table.style = "Light Grid Accent 1"
    info_table.alignment = WD_TABLE_ALIGNMENT.CENTER

    basic_info = [
        ("专利号", patent_info.get("patent_number", "")),
        ("标题", patent_info.get("title", "")),
        ("专利权人/申请人", patent_info.get("assignee", "")),
        ("发明人", patent_info.get("inventors", "")),
        ("申请日", patent_info.get("filing_date", "")),
        ("公开/授权日", patent_info.get("publication_date", "")),
        ("IPC分类号", patent_info.get("ipc_classification", "")),
        ("CPC分类号", patent_info.get("cpc_classification", "")),
        ("引用文献", patent_info.get("citations", "")),
    ]

    for label, value in basic_info:
        if value:
            row = info_table.add_row()
            row.cells[0].text = label
            row.cells[1].text = str(value)
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    paragraph.paragraph_format.space_after = Pt(2)
                    for run in paragraph.runs:
                        run.font.size = Pt(11)

    doc.add_paragraph()

    # === Section 2: Technical Background ===
    add_section_heading(doc, "二、技术背景", level=1)
    add_body_text(doc, analysis_data.get("technical_background", ""))

    # === Section 3: Core Technical Problem ===
    add_section_heading(doc, "三、核心技术问题", level=1)
    add_body_text(doc, analysis_data.get("core_problem", ""))

    # === Section 4: Claims Analysis ===
    add_section_heading(doc, "四、权利要求分析", level=1)

    claims = analysis_data.get("claims_analysis", [])
    if isinstance(claims, list):
        for i, claim in enumerate(claims):
            if isinstance(claim, dict):
                claim_text = claim.get("text", "")
                claim_type = claim.get("type", "")
                claim_analysis = claim.get("analysis", "")
                add_section_heading(doc, f"权利要求 {i + 1}", level=2)
                if claim_type:
                    p = doc.add_paragraph()
                    run_label = p.add_run("类型：")
                    run_label.bold = True
                    run = p.add_run(claim_type)
                p = doc.add_paragraph()
                run_label = p.add_run("内容：")
                run_label.bold = True
                add_body_text(doc, claim_text)
                if claim_analysis:
                    p = doc.add_paragraph()
                    run_label = p.add_run("分析：")
                    run_label.bold = True
                    add_body_text(doc, claim_analysis)

                # Insert figure if this claim references a specific figure page
                claim_figures = claim.get("figure_pages", [])
                if claim_figures:
                    add_figures_for_pages(doc, claim_figures, f"权利要求 {i+1} 附图")
    elif isinstance(claims, str):
        add_body_text(doc, claims)

    # === Section 5: Key Technical Solutions ===
    add_section_heading(doc, "五、关键技术方案", level=1)
    key_tech = analysis_data.get("key_technology", "")
    if isinstance(key_tech, str):
        add_body_text(doc, key_tech)
    elif isinstance(key_tech, list):
        for item in key_tech:
            if isinstance(item, dict):
                title = item.get("title", "")
                desc = item.get("description", "")
                figure_pages = item.get("figure_pages", [])
                if title:
                    p = doc.add_paragraph()
                    run = p.add_run(title)
                    run.bold = True
                    run.font.size = Pt(12)
                if desc:
                    add_body_text(doc, desc)
                if figure_pages:
                    add_figures_for_pages(doc, figure_pages, f"技术方案附图：{title}")
            elif isinstance(item, str):
                add_body_text(doc, item)

    # === Section 6: Figures ===
    add_section_heading(doc, "六、附图说明", level=1)

    figure_pages = analysis_data.get("figure_pages", [])
    if figure_pages:
        add_figures_for_pages(doc, figure_pages, "附图")
    elif images_dir:
        all_pages = sorted(page_images.keys())
        if all_pages:
            add_body_text(doc, "以下为本专利的附图：")
            add_figures_for_pages(doc, all_pages, "附图")
        else:
            doc.add_paragraph("（本专利无附图或附图不可用）")
    else:
        doc.add_paragraph("（未提取附图，如需包含附图请使用 --images-dir 参数重新提取）")

    # === Section 7: Technical Effects & Innovations ===
    add_section_heading(doc, "七、技术效果与创新点", level=1)
    innovations = analysis_data.get("innovations", "")
    add_body_text(doc, innovations)

    # === Section 8: Similar Patents Comparison ===
    add_section_heading(doc, "八、相似专利对比", level=1)

    similar_patents = analysis_data.get("similar_patents", [])
    if similar_patents:
        for i, sp in enumerate(similar_patents):
            if isinstance(sp, dict):
                sp_number = sp.get("patent_number", f"相似专利 {i + 1}")
                sp_title = sp.get("title", "")
                sp_analysis = sp.get("analysis", "")
                sp_similarity = sp.get("similarity", "")

                p = doc.add_paragraph()
                run = p.add_run(sp_number)
                run.bold = True
                run.font.size = Pt(12)

                if sp_title:
                    p = doc.add_paragraph()
                    run_label = p.add_run("标题：")
                    run_label.bold = True
                    p.add_run(sp_title)

                if sp_analysis:
                    p = doc.add_paragraph()
                    run_label = p.add_run("分析：")
                    run_label.bold = True
                    add_body_text(doc, sp_analysis)

                if sp_similarity:
                    p = doc.add_paragraph()
                    run_label = p.add_run("相似度/关系：")
                    run_label.bold = True
                    p.add_run(sp_similarity)

                doc.add_paragraph()
    else:
        doc.add_paragraph("（未发现高度相似的专利）")

    # === Section 9: Summary ===
    add_section_heading(doc, "九、总结与评价", level=1)
    add_body_text(doc, analysis_data.get("summary", ""))

    doc.save(output_path)
    print(f"Report saved to: {output_path}")


def main():
    parser = argparse.ArgumentParser(description="Generate patent analysis Word report")
    parser.add_argument("input_json", help="Path to input analysis JSON")
    parser.add_argument("output_docx", help="Path to output .docx file")
    parser.add_argument("--images-dir", help="Directory containing page images for figures", default=None)
    args = parser.parse_args()

    if not os.path.isfile(args.input_json):
        print(f"Error: file not found: {args.input_json}")
        sys.exit(1)

    with open(args.input_json, "r", encoding="utf-8") as f:
        analysis_data = json.load(f)

    Path(args.output_docx).parent.mkdir(parents=True, exist_ok=True)
    create_report(analysis_data, args.output_docx, images_dir=args.images_dir)


if __name__ == "__main__":
    main()
