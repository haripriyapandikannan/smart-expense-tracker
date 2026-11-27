import os
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


def set_cell_background(cell, fill_hex):
    """Set cell background color in docx table."""
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill_hex)
    tcPr.append(shd)


def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    """Set padding inside a table cell."""
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)


def add_custom_heading(doc, text, level=1, align=WD_ALIGN_PARAGRAPH.LEFT, space_before=12, space_after=6):
    """Helper to add standard academic headings."""
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    run = p.add_run(text)
    run.bold = True
    run.font.name = 'Times New Roman'
    if level == 1:
        run.font.size = Pt(16)
        run.font.color.rgb = RGBColor(0, 0, 0)
    elif level == 2:
        run.font.size = Pt(14)
        run.font.color.rgb = RGBColor(0, 0, 0)
    else:
        run.font.size = Pt(12)
        run.font.color.rgb = RGBColor(0, 0, 0)
    return p


def add_body_paragraph(doc, text, bold_prefix="", space_after=6, line_spacing=1.5, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    """Helper for body paragraphs matching Anna University academic format."""
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = line_spacing
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        r_pre.bold = True
        r_pre.font.name = 'Times New Roman'
        r_pre.font.size = Pt(12)
    run = p.add_run(text)
    run.font.name = 'Times New Roman'
    run.font.size = Pt(12)
    return p


def add_bullet_point(doc, bold_prefix, text):
    """Add professional bullet point."""
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.25
    r_b = p.add_run(bold_prefix)
    r_b.bold = True
    r_b.font.name = 'Times New Roman'
    r_b.font.size = Pt(12)
    r_t = p.add_run(text)
    r_t.font.name = 'Times New Roman'
    r_t.font.size = Pt(12)
    return p


def create_report():
    doc = docx.Document()

    # Configure Margins (Left 1.25" for binding, Top/Bottom/Right 1.0")
    for section in doc.sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.25)
        section.right_margin = Inches(1.0)

    # -------------------------------------------------------------
    # PAGE 1: TITLE / COVER PAGE
    # -------------------------------------------------------------
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(36)
    p_title.paragraph_format.space_after = Pt(24)
    r = p_title.add_run("SUMMER INTERNSHIP REPORT")
    r.bold = True
    r.font.name = 'Times New Roman'
    r.font.size = Pt(20)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(12)
    r = p_sub.add_run("Submitted by")
    r.italic = True
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)

    p_cand = doc.add_paragraph()
    p_cand.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cand.paragraph_format.space_after = Pt(36)
    r_name = p_cand.add_run("HARIPRIYA S          ")
    r_name.bold = True
    r_name.font.name = 'Times New Roman'
    r_name.font.size = Pt(14)
    r_reg = p_cand.add_run("911723104038")
    r_reg.bold = True
    r_reg.font.name = 'Times New Roman'
    r_reg.font.size = Pt(14)

    p_deg = doc.add_paragraph()
    p_deg.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_deg.paragraph_format.space_after = Pt(6)
    r = p_deg.add_run("In partial fulfillment of the award of the degree of")
    r.italic = True
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)

    p_be = doc.add_paragraph()
    p_be.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_be.paragraph_format.space_after = Pt(6)
    r = p_be.add_run("BACHELOR OF ENGINEERING\nIN\nCOMPUTER SCIENCE AND ENGINEERING")
    r.bold = True
    r.font.name = 'Times New Roman'
    r.font.size = Pt(14)

    p_guide_label = doc.add_paragraph()
    p_guide_label.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_guide_label.paragraph_format.space_before = Pt(24)
    p_guide_label.paragraph_format.space_after = Pt(6)
    r = p_guide_label.add_run("Under the guidance of")
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)

    p_guide = doc.add_paragraph()
    p_guide.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_guide.paragraph_format.space_after = Pt(36)
    r = p_guide.add_run("Mr. S. KARTHIK, M.Tech.,\nTECHNICAL LEAD & ARCHITECT\nCODEBIND TECHNOLOGIES, CHENNAI")
    r.bold = True
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)

    p_college = doc.add_paragraph()
    p_college.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_college.paragraph_format.space_before = Pt(36)
    p_college.paragraph_format.space_after = Pt(6)
    r = p_college.add_run("MOUNT ZION COLLEGE OF ENGINEERING AND TECHNOLOGY\n(AUTONOMOUS) - PUDUKKOTTAI 622 507\nANNA UNIVERSITY: CHENNAI 600025\n\nJULY 2026")
    r.bold = True
    r.font.name = 'Times New Roman'
    r.font.size = Pt(13)

    doc.add_page_break()

    # -------------------------------------------------------------
    # PAGE 2: TABLE OF CONTENTS
    # -------------------------------------------------------------
    add_custom_heading(doc, "CONTENTS", level=1, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=12, space_after=18)

    toc_table = doc.add_table(rows=1, cols=3)
    toc_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    toc_table.autofit = False

    hdr_cells = toc_table.rows[0].cells
    hdr_cells[0].width = Inches(1.2)
    hdr_cells[1].width = Inches(4.3)
    hdr_cells[2].width = Inches(1.0)
    hdr_cells[0].paragraphs[0].add_run("CHAPTER NO").bold = True
    hdr_cells[1].paragraphs[0].add_run("PARTICULARS").bold = True
    hdr_cells[2].paragraphs[0].add_run("PAGE NO").bold = True
    for c in hdr_cells:
        c.paragraphs[0].runs[0].font.name = 'Times New Roman'
        c.paragraphs[0].runs[0].font.size = Pt(11)
        c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_background(c, "E2E8F0")

    toc_data = [
        ("i.", "Bonafide Certificate", "6"),
        ("ii.", "Declaration", "7"),
        ("iii.", "Certificate of Internship", "10"),
        ("iv.", "Acknowledgment", "11"),
        ("v.", "Weekly Overview of Internship Activities", "12"),
        ("vi.", "Abstract", "14"),
        ("I", "Introduction", "15"),
        ("II", "Company Profile (CodeBind Technologies)", "20"),
        ("III", "Functioning of Various Departments", "25"),
        ("IV", "Summer Internship Training", "29"),
        ("V", "Project Work: Smart Expense Tracker with Analytics and Budget Alerts", "33"),
        ("VI", "Conclusion and Future Enhancements", "51")
    ]

    for item in toc_data:
        row = toc_table.add_row()
        cells = row.cells
        cells[0].width = Inches(1.2)
        cells[1].width = Inches(4.3)
        cells[2].width = Inches(1.0)
        cells[0].paragraphs[0].add_run(item[0]).font.name = 'Times New Roman'
        cells[0].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        cells[1].paragraphs[0].add_run(item[1]).font.name = 'Times New Roman'
        cells[2].paragraphs[0].add_run(item[2]).font.name = 'Times New Roman'
        cells[2].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        for c in cells:
            c.paragraphs[0].runs[0].font.size = Pt(11)
            set_cell_margins(c, top=80, bottom=80, left=120, right=120)

    doc.add_page_break()

    # -------------------------------------------------------------
    # PAGE 3: LIST OF TABLES & LIST OF FIGURES
    # -------------------------------------------------------------
    add_custom_heading(doc, "LIST OF TABLES", level=1, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=12, space_after=12)
    tbl_list = doc.add_table(rows=1, cols=3)
    tbl_list.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_cells = tbl_list.rows[0].cells
    tbl_cells[0].width = Inches(1.2)
    tbl_cells[1].width = Inches(4.3)
    tbl_cells[2].width = Inches(1.0)
    tbl_cells[0].paragraphs[0].add_run("TABLE NO").bold = True
    tbl_cells[1].paragraphs[0].add_run("TITLE").bold = True
    tbl_cells[2].paragraphs[0].add_run("PAGE NO").bold = True
    for c in tbl_cells:
        c.paragraphs[0].runs[0].font.name = 'Times New Roman'
        c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_background(c, "E2E8F0")

    table_entries = [
        ("5.1", "Software & Hardware Development Tools", "34"),
        ("5.2", "Users Relational Database Schema", "35"),
        ("5.3", "Financial Transactions Database Schema", "35"),
        ("5.4", "Monthly Category Budgets Database Schema", "45"),
        ("5.5", "Automated Budget Alerts Database Schema", "46"),
        ("5.6", "Savings Goals Database Schema", "46")
    ]
    for te in table_entries:
        r = tbl_list.add_row()
        r.cells[0].paragraphs[0].add_run(te[0]).font.name = 'Times New Roman'
        r.cells[0].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        r.cells[1].paragraphs[0].add_run(te[1]).font.name = 'Times New Roman'
        r.cells[2].paragraphs[0].add_run(te[2]).font.name = 'Times New Roman'
        r.cells[2].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        for c in r.cells:
            c.paragraphs[0].runs[0].font.size = Pt(11)
            set_cell_margins(c, top=60, bottom=60, left=100, right=100)

    doc.add_paragraph().paragraph_format.space_before = Pt(18)
    add_custom_heading(doc, "LIST OF FIGURES", level=1, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=12, space_after=12)
    fig_list = doc.add_table(rows=1, cols=3)
    fig_list.alignment = WD_TABLE_ALIGNMENT.CENTER
    fig_cells = fig_list.rows[0].cells
    fig_cells[0].width = Inches(1.2)
    fig_cells[1].width = Inches(4.3)
    fig_cells[2].width = Inches(1.0)
    fig_cells[0].paragraphs[0].add_run("FIGURE NO").bold = True
    fig_cells[1].paragraphs[0].add_run("TITLE").bold = True
    fig_cells[2].paragraphs[0].add_run("PAGE NO").bold = True
    for c in fig_cells:
        c.paragraphs[0].runs[0].font.name = 'Times New Roman'
        c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_background(c, "E2E8F0")

    fig_entries = [
        ("5.1", "User Secure Registration Module", "37"),
        ("5.2", "User Authentication & Sign In Page", "38"),
        ("5.3", "Financial Dashboard & Key Metrics Overview", "39"),
        ("5.4", "Transaction Management Ledger & Search Filters", "39"),
        ("5.5", "Monthly Category Budget Utilization Progress", "40"),
        ("5.6", "Real-Time Notifications Center & Alert Badges", "41"),
        ("5.7", "Spending Analytics & 6-Month Income vs Expense Trend", "42"),
        ("5.8", "Linear Run-Rate Month-End Expense Forecasting", "44"),
        ("5.9", "Savings Goals Progress & Required Monthly Contribution", "46"),
        ("5.10", "Financial Summary Reports & Protected CSV Export", "47"),
        ("5.11", "MySQL Database Schema Structure & Table Verification", "50")
    ]
    for fe in fig_entries:
        r = fig_list.add_row()
        r.cells[0].paragraphs[0].add_run(fe[0]).font.name = 'Times New Roman'
        r.cells[0].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        r.cells[1].paragraphs[0].add_run(fe[1]).font.name = 'Times New Roman'
        r.cells[2].paragraphs[0].add_run(fe[2]).font.name = 'Times New Roman'
        r.cells[2].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        for c in r.cells:
            c.paragraphs[0].runs[0].font.size = Pt(11)
            set_cell_margins(c, top=60, bottom=60, left=100, right=100)

    doc.add_page_break()

    # -------------------------------------------------------------
    # PAGE 4: LIST OF ABBREVIATIONS
    # -------------------------------------------------------------
    add_custom_heading(doc, "LIST OF ABBREVIATIONS", level=1, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=12, space_after=18)
    abbr_table = doc.add_table(rows=1, cols=2)
    abbr_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    ac = abbr_table.rows[0].cells
    ac[0].width = Inches(2.2)
    ac[1].width = Inches(4.3)
    ac[0].paragraphs[0].add_run("ABBREVIATED FORM").bold = True
    ac[1].paragraphs[0].add_run("EXPANDED FORM").bold = True
    for c in ac:
        c.paragraphs[0].runs[0].font.name = 'Times New Roman'
        set_cell_background(c, "E2E8F0")

    abbr_data = [
        ("API", "Application Programming Interface"),
        ("CSS", "Cascading Style Sheets"),
        ("CSRF", "Cross-Site Request Forgery"),
        ("DBMS", "DataBase Management System"),
        ("HTML", "HyperText Markup Language"),
        ("HTTP", "HyperText Transfer Protocol"),
        ("INR", "Indian Rupee (₹)"),
        ("JSON", "JavaScript Object Notation"),
        ("JS", "JavaScript"),
        ("MVC", "Model View Controller"),
        ("MYSQL", "My Structured Query Language"),
        ("ORM", "Object Relational Mapping"),
        ("REST", "Representational State Transfer"),
        ("SDLC", "Software Development Life Cycle"),
        ("SQL", "Structured Query Language"),
        ("UI / UX", "User Interface / User Experience"),
        ("CRUD", "Create, Read, Update and Delete"),
        ("URL", "Uniform Resource Locator"),
        ("WSGI", "Web Server Gateway Interface")
    ]
    for ad in abbr_data:
        r = abbr_table.add_row()
        r.cells[0].paragraphs[0].add_run(ad[0]).font.name = 'Times New Roman'
        r.cells[0].paragraphs[0].runs[0].bold = True
        r.cells[1].paragraphs[0].add_run(ad[1]).font.name = 'Times New Roman'
        for c in r.cells:
            c.paragraphs[0].runs[0].font.size = Pt(11)
            set_cell_margins(c, top=60, bottom=60, left=100, right=100)

    doc.add_page_break()

    # -------------------------------------------------------------
    # PAGE 5: LIST OF APPENDICES
    # -------------------------------------------------------------
    add_custom_heading(doc, "LIST OF APPENDICES", level=1, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=12, space_after=18)
    app_table = doc.add_table(rows=1, cols=2)
    app_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    apc = app_table.rows[0].cells
    apc[0].width = Inches(2.2)
    apc[1].width = Inches(4.3)
    apc[0].paragraphs[0].add_run("APPENDIX").bold = True
    apc[1].paragraphs[0].add_run("TITLE").bold = True
    for c in apc:
        c.paragraphs[0].runs[0].font.name = 'Times New Roman'
        set_cell_background(c, "E2E8F0")

    app_data = [
        ("APPENDIX A", "Python Application Source Code & Route Controllers"),
        ("APPENDIX B", "MySQL Relational Database Script (schema.sql)"),
        ("APPENDIX C", "RESTful API Specification & Endpoint Documentation"),
        ("APPENDIX D", "Project Graphical User Interface Screenshots"),
        ("APPENDIX E", "GitHub Version Control Repository & Deployment Manifest")
    ]
    for a in app_data:
        r = app_table.add_row()
        r.cells[0].paragraphs[0].add_run(a[0]).font.name = 'Times New Roman'
        r.cells[0].paragraphs[0].runs[0].bold = True
        r.cells[1].paragraphs[0].add_run(a[1]).font.name = 'Times New Roman'
        for c in r.cells:
            c.paragraphs[0].runs[0].font.size = Pt(11)
            set_cell_margins(c, top=80, bottom=80, left=100, right=100)

    doc.add_page_break()

    # -------------------------------------------------------------
    # PAGE 6: BONAFIDE CERTIFICATE
    # -------------------------------------------------------------
    add_custom_heading(doc, "BONAFIDE CERTIFICATE", level=1, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=24, space_after=24)
    add_body_paragraph(
        doc,
        "This is to certify that the Summer Internship Report submitted in partial fulfillment of the requirements for the award of the Degree of BACHELOR OF ENGINEERING is a record of original training undergone by HARIPRIYA S (911723104038) during the academic year 2026 of her study in the Department of COMPUTER SCIENCE AND ENGINEERING, Mount Zion College Of Engineering and Technology under my supervision, and the report has not formed the basis for the award of any Degree/Fellowship or other similar titles to any candidate of any University."
    )

    doc.add_paragraph().paragraph_format.space_before = Pt(48)
    p_sig = doc.add_paragraph()
    p_sig.paragraph_format.line_spacing = 1.5
    p_sig.add_run("Place: Pudukkottai\nDate:                                                                                 Signature of Guide\n\n\n\n")

    p_hod = doc.add_paragraph()
    p_hod.paragraph_format.line_spacing = 1.3
    r1 = p_hod.add_run("Department Internship Coordinator                           Head of the Department\n")
    r1.bold = True
    r2 = p_hod.add_run("Ms. K. Nisha, M.E.,                                                    Mrs. D. Elavarasi, M.E., Ph.D*.\nAssistant Professor, CSE                                            Associate Professor & Head, CSE")

    p_viva = doc.add_paragraph()
    p_viva.paragraph_format.space_before = Pt(48)
    p_viva.add_run("Submitted for the Industrial Internship Training Viva-Voce examination held on ____________________\n\n\n\nInternal Examiner                                                               External Examiner")

    doc.add_page_break()

    # -------------------------------------------------------------
    # PAGE 7: DECLARATION
    # -------------------------------------------------------------
    add_custom_heading(doc, "DECLARATION", level=1, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=24, space_after=24)
    add_body_paragraph(
        doc,
        "I am, HARIPRIYA S, hereby declare that the Summer Internship Report submitted to the Mount Zion College Of Engineering And Technology in partial fulfillment of the requirements for the award of the Degree of Bachelor of Engineering is a record of original training undergone by me during the period 30 Days (June 2026) under the supervision and guidance of Mr. S. Karthik, M.Tech., Technical Lead, CodeBind Technologies, Chennai, and it has not formed the basis for the award of any Degree/Fellowship or other similar title to any candidate of any University."
    )

    doc.add_paragraph().paragraph_format.space_before = Pt(72)
    p_dec_sig = doc.add_paragraph()
    p_dec_sig.paragraph_format.line_spacing = 2.0
    p_dec_sig.add_run("Place: Pudukkottai\nDate:                                                                                 Signature of the Student\n                                                                                        (HARIPRIYA S)")

    doc.add_page_break()

    # -------------------------------------------------------------
    # PAGES 8-10: CERTIFICATES & PERMISSION LETTER (REFERENCE PLACEHOLDERS)
    # -------------------------------------------------------------
    add_custom_heading(doc, "PERMISSION LETTER", level=1, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=24, space_after=18)
    add_body_paragraph(
        doc,
        "[Official Institutional Permission Letter issued by the Head of the Department, Computer Science and Engineering, Mount Zion College of Engineering and Technology, permitting Ms. HARIPRIYA S (Reg. No: 911723104038) to undergo one-month industrial training at CodeBind Technologies, Chennai from June 2026 to July 2026.]",
        align=WD_ALIGN_PARAGRAPH.CENTER
    )
    doc.add_page_break()

    add_custom_heading(doc, "ATTENDANCE CERTIFICATE", level=1, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=24, space_after=18)
    add_body_paragraph(
        doc,
        "[Official Attendance Certificate certified by CodeBind Technologies, Chennai, verifying 100% attendance and active participation by Ms. HARIPRIYA S (Reg. No: 911723104038) in the Full Stack Web Development Industrial Training from 06.06.2026 to 03.07.2026.]",
        align=WD_ALIGN_PARAGRAPH.CENTER
    )
    doc.add_page_break()

    add_custom_heading(doc, "CERTIFICATE OF INTERNSHIP", level=1, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=24, space_after=18)
    add_body_paragraph(
        doc,
        "[Official Certificate of Internship issued by CodeBind Technologies, Chennai, confirming the successful completion of the one-month Internship Training in Python Full Stack Web Development with Excellent performance rating.]",
        align=WD_ALIGN_PARAGRAPH.CENTER
    )
    doc.add_page_break()

    # -------------------------------------------------------------
    # PAGE 11: ACKNOWLEDGMENT
    # -------------------------------------------------------------
    add_custom_heading(doc, "ACKNOWLEDGMENT", level=1, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=18, space_after=18)
    add_body_paragraph(
        doc,
        "I am excited to confirm my participation in the internship training program at CodeBind Technologies, Chennai. My internship commenced on 06.06.2026 and concluded on 03.07.2026. I am committed to bringing my best efforts and learning extensively from your esteemed team. Thank you for this invaluable opportunity, and I am grateful to have been a part of this experience."
    )
    add_body_paragraph(
        doc,
        "I extend my sincere thanks to the Management of CodeBind Technologies, Chennai, for granting me this valuable opportunity to intern as a Full Stack Software Developer. The exposure I received while working on real-time projects significantly enhanced my technical understanding and practical programming skills."
    )
    add_body_paragraph(
        doc,
        "I am equally grateful to the Management of Mount Zion College of Engineering and Technology for facilitating this internship opportunity and creating a platform that bridges academic knowledge with industry practices."
    )
    add_body_paragraph(
        doc,
        "My heartfelt thanks to our Head of the Institution, for continuous encouragement and support in academic and professional development."
    )
    add_body_paragraph(
        doc,
        "I also wish to express my appreciation to our Head of the Department, Mrs. D. Elavarasi, M.E., Ph.D*., for her constant motivation and academic guidance throughout this journey."
    )
    add_body_paragraph(
        doc,
        "I would like to acknowledge and thank my Faculty Guide, Ms. K. Nisha, M.E., for her unwavering support, valuable suggestions, and encouragement during my internship tenure."
    )
    add_body_paragraph(
        doc,
        "I would like to express my heartfelt thanks to Mr. S. Karthik, Technical Lead and Reporting Manager, and Ms. Priya R, Team – Human Resources, CodeBind Technologies, for their constant guidance, encouragement, and technical mentorship throughout the internship. Their valuable suggestions and constructive reviews helped me successfully complete my internship training and project implementation."
    )

    doc.add_page_break()

    # -------------------------------------------------------------
    # PAGES 12-13: OVERVIEW OF INTERNSHIP ACTIVITIES
    # -------------------------------------------------------------
    add_custom_heading(doc, "OVERVIEW OF INTERNSHIP ACTIVITIES", level=1, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=12, space_after=18)

    add_custom_heading(doc, "1st WEEK (Frontend Fundamentals & UI Frameworks)", level=2, space_before=6, space_after=6)
    w1_tbl = doc.add_table(rows=1, cols=3)
    w1_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = w1_tbl.rows[0].cells
    c[0].width = Inches(1.2)
    c[1].width = Inches(1.3)
    c[2].width = Inches(4.0)
    c[0].paragraphs[0].add_run("DATE").bold = True
    c[1].paragraphs[0].add_run("DAY").bold = True
    c[2].paragraphs[0].add_run("NAME OF THE TOPIC / MODULE COMPLETED").bold = True
    for x in c:
        x.paragraphs[0].runs[0].font.name = 'Times New Roman'
        x.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_background(x, "E2E8F0")

    w1_data = [
        ("06.06.2026", "Saturday", "Corporate Orientation Session, Overview of CodeBind Technologies & Project Life Cycle"),
        ("08.06.2026", "Monday", "HTML5 Semantic Architecture: Header, Nav, Sections, Forms, and Accessible Form Controls"),
        ("09.06.2026", "Tuesday", "Advanced HTML5 Forms, Numeric Inputs, Validation Attributes, and Table Structuring"),
        ("10.06.2026", "Wednesday", "CSS3 Fundamentals: Box Model, Flexbox Grid Systems, Color Schemes, and Typography"),
        ("11.06.2026", "Thursday", "Bootstrap 5 Framework: Components, Cards, Modals, Responsive Layouts, and Offcanvas Navbars"),
        ("12.06.2026", "Friday", "Responsive UI Design Implementation, Custom SaaS Financial Themes, and Mobile-Friendly Views")
    ]
    for row in w1_data:
        r = w1_tbl.add_row()
        r.cells[0].paragraphs[0].add_run(row[0]).font.name = 'Times New Roman'
        r.cells[0].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        r.cells[1].paragraphs[0].add_run(row[1]).font.name = 'Times New Roman'
        r.cells[2].paragraphs[0].add_run(row[2]).font.name = 'Times New Roman'
        for cell in r.cells:
            cell.paragraphs[0].runs[0].font.size = Pt(10.5)
            set_cell_margins(cell, top=50, bottom=50, left=80, right=80)

    doc.add_paragraph().paragraph_format.space_before = Pt(12)
    add_custom_heading(doc, "2nd WEEK (Client-Side Logic, Fetch API & Chart.js)", level=2, space_before=6, space_after=6)
    w2_tbl = doc.add_table(rows=1, cols=3)
    w2_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = w2_tbl.rows[0].cells
    c[0].width = Inches(1.2)
    c[1].width = Inches(1.3)
    c[2].width = Inches(4.0)
    c[0].paragraphs[0].add_run("DATE").bold = True
    c[1].paragraphs[0].add_run("DAY").bold = True
    c[2].paragraphs[0].add_run("NAME OF THE TOPIC / MODULE COMPLETED").bold = True
    for x in c:
        x.paragraphs[0].runs[0].font.name = 'Times New Roman'
        x.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_background(x, "E2E8F0")

    w2_data = [
        ("13.06.2026", "Saturday", "JavaScript ES6+ Syntax, Data Types, Arrays, Objects, Arrow Functions, and Destructuring"),
        ("15.06.2026", "Monday", "DOM Manipulation, Event Listeners, Dynamic Form Updates, and Dynamic Dropdowns"),
        ("16.06.2026", "Tuesday", "Indian Numbering System Formatting Algorithm (Lakhs & Crores Currency Display)"),
        ("17.06.2026", "Wednesday", "Asynchronous JavaScript: Promises, Async/Await, and Fetch API HTTP Calls"),
        ("18.06.2026", "Thursday", "Chart.js 4 Integration: Doughnut Charts, Bar Charts, Multi-Axis Line Trends, and Canvas Tuning"),
        ("19.06.2026", "Friday", "Client-Side Form Validation, CSRF Token Header Injection, and Interactive Modal Handlers")
    ]
    for row in w2_data:
        r = w2_tbl.add_row()
        r.cells[0].paragraphs[0].add_run(row[0]).font.name = 'Times New Roman'
        r.cells[0].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        r.cells[1].paragraphs[0].add_run(row[1]).font.name = 'Times New Roman'
        r.cells[2].paragraphs[0].add_run(row[2]).font.name = 'Times New Roman'
        for cell in r.cells:
            cell.paragraphs[0].runs[0].font.size = Pt(10.5)
            set_cell_margins(cell, top=50, bottom=50, left=80, right=80)

    doc.add_page_break()

    add_custom_heading(doc, "3rd WEEK (Backend Architecture, Flask & Security)", level=2, space_before=6, space_after=6)
    w3_tbl = doc.add_table(rows=1, cols=3)
    w3_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = w3_tbl.rows[0].cells
    c[0].width = Inches(1.2)
    c[1].width = Inches(1.3)
    c[2].width = Inches(4.0)
    c[0].paragraphs[0].add_run("DATE").bold = True
    c[1].paragraphs[0].add_run("DAY").bold = True
    c[2].paragraphs[0].add_run("NAME OF THE TOPIC / MODULE COMPLETED").bold = True
    for x in c:
        x.paragraphs[0].runs[0].font.name = 'Times New Roman'
        x.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_background(x, "E2E8F0")

    w3_data = [
        ("20.06.2026", "Saturday", "Introduction to Python 3.13, Virtual Environments (venv), and Flask Microframework"),
        ("22.06.2026", "Monday", "Flask Application Factory Pattern, Blueprint Modularization, and Jinja2 Template Inheritance"),
        ("23.06.2026", "Tuesday", "Flask-Login Session Management, Werkzeug Password Hashing, and Route Protection"),
        ("24.06.2026", "Wednesday", "Flask-WTF CSRF Protection, Form Security, and Brute-Force Login Rate Throttling"),
        ("25.06.2026", "Thursday", "Financial Accuracy with Python Decimal, Currency Utilities, and Asia/Kolkata Timezone Engine"),
        ("26.06.2026", "Friday", "RESTful API Design: HTTP GET, POST, PUT, DELETE Endpoints, and Consistent JSON Response Formats")
    ]
    for row in w3_data:
        r = w3_tbl.add_row()
        r.cells[0].paragraphs[0].add_run(row[0]).font.name = 'Times New Roman'
        r.cells[0].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        r.cells[1].paragraphs[0].add_run(row[1]).font.name = 'Times New Roman'
        r.cells[2].paragraphs[0].add_run(row[2]).font.name = 'Times New Roman'
        for cell in r.cells:
            cell.paragraphs[0].runs[0].font.size = Pt(10.5)
            set_cell_margins(cell, top=50, bottom=50, left=80, right=80)

    doc.add_paragraph().paragraph_format.space_before = Pt(12)
    add_custom_heading(doc, "4th WEEK (Database Engineering, Project Integration & Testing)", level=2, space_before=6, space_after=6)
    w4_tbl = doc.add_table(rows=1, cols=3)
    w4_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = w4_tbl.rows[0].cells
    c[0].width = Inches(1.2)
    c[1].width = Inches(1.3)
    c[2].width = Inches(4.0)
    c[0].paragraphs[0].add_run("DATE").bold = True
    c[1].paragraphs[0].add_run("DAY").bold = True
    c[2].paragraphs[0].add_run("NAME OF THE TOPIC / MODULE COMPLETED").bold = True
    for x in c:
        x.paragraphs[0].runs[0].font.name = 'Times New Roman'
        x.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_background(x, "E2E8F0")

    w4_data = [
        ("27.06.2026", "Saturday", "MySQL 8+ Database Design, Relational Modeling, Foreign Keys with CASCADE, and Indexes"),
        ("29.06.2026", "Monday", "Flask-SQLAlchemy ORM Integration, Model Migrations, and Dual-Database Configuration"),
        ("30.06.2026", "Tuesday", "Budget Alert Engine: 80%, 100%, 120% Triggers, Deduplication, and Automatic Reconciliation"),
        ("01.07.2026", "Wednesday", "Explainable Linear Month-End Forecasting, Savings Goals, and Protected CSV Report Generation"),
        ("02.07.2026", "Thursday", "Automated Testing Suite Development with pytest (36 Test Cases Passing 100%)"),
        ("03.07.2026", "Friday", "Project Demonstration, Viva-Voce Evaluation, Code Review, and Final Internship Completion")
    ]
    for row in w4_data:
        r = w4_tbl.add_row()
        r.cells[0].paragraphs[0].add_run(row[0]).font.name = 'Times New Roman'
        r.cells[0].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        r.cells[1].paragraphs[0].add_run(row[1]).font.name = 'Times New Roman'
        r.cells[2].paragraphs[0].add_run(row[2]).font.name = 'Times New Roman'
        for cell in r.cells:
            cell.paragraphs[0].runs[0].font.size = Pt(10.5)
            set_cell_margins(cell, top=50, bottom=50, left=80, right=80)

    doc.add_page_break()

    # -------------------------------------------------------------
    # PAGE 14: ABSTRACT
    # -------------------------------------------------------------
    add_custom_heading(doc, "ABSTRACT", level=1, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=18, space_after=18)
    add_body_paragraph(
        doc,
        "This report presents the knowledge, industry methodologies, and practical experience gained during my 30-day Summer Internship at CodeBind Technologies, Chennai, from 06.06.2026 to 03.07.2026, in the specialized domain of Python Full Stack Web Development. The internship provided extensive exposure to modern web software engineering through structured classroom training, hands-on coding modules, real-time debugging tasks, and end-to-end full-stack project development. It effectively bridged the gap between academic computer science theory and production-grade software engineering practices."
    )
    add_body_paragraph(
        doc,
        "During the training, I acquired in-depth expertise in frontend technologies including HTML5, CSS3, JavaScript ES6+, Bootstrap 5, and Chart.js for data visualization. In backend engineering, I mastered Python 3, Flask microframework, Flask-SQLAlchemy Object Relational Mapping (ORM), Flask-Login session management, Flask-WTF Cross-Site Request Forgery (CSRF) protection, and MySQL relational database management. Crucial architectural concepts such as the Application Factory pattern, Blueprint modularization, Decimal financial precision, and formula-injection defenses for CSV data exports were thoroughly implemented."
    )
    add_body_paragraph(
        doc,
        "As part of the internship curriculum, I designed, developed, and evaluated an end-to-end full-stack web application titled \"Smart Expense Tracker with Analytics and Budget Alerts\". The application resolves the critical shortcomings of manual personal expense tracking by providing automated category budget limits, instant threshold alerts (80% Warning, 100% Limit Reached, 120% Critical Overspending), an explainable linear month-end expense forecasting engine, dynamic savings goal milestones, and interactive Chart.js financial dashboards. The system adheres strictly to Indian financial formatting standards (₹ INR, Lakhs/Crores) and the Asia/Kolkata timezone."
    )
    add_body_paragraph(
        doc,
        "Overall, the internship strengthened my technical problem-solving capabilities, database modeling skills, analytical thinking, and automated software testing proficiency with pytest. It provided valuable exposure to corporate IT workflows and established a solid foundation for my academic final-year project and future professional career in software engineering."
    )

    doc.add_page_break()

    # -------------------------------------------------------------
    # CHAPTER I: INTRODUCTION
    # -------------------------------------------------------------
    add_custom_heading(doc, "CHAPTER I\nINTRODUCTION", level=1, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=18, space_after=18)
    add_body_paragraph(
        doc,
        "Industrial training plays a vital role in transforming an engineering student into an industry-ready professional. It offers students an invaluable opportunity to apply classroom computer science principles to solve tangible business challenges while experiencing corporate workplace ethics, Agile engineering methodologies, and production-grade development standards. Undergoing industrial internship training significantly enhances a student's technical abilities, debugging aptitude, project documentation skills, and collaborative teamwork."
    )
    add_body_paragraph(
        doc,
        "As a mandatory component of the academic curriculum for the award of Bachelor of Engineering in Computer Science and Engineering at Mount Zion College of Engineering and Technology, I successfully completed a 30-day Summer Internship at CodeBind Technologies, Chennai, from 06.06.2026 to 03.07.2026. The training program focused on Python Full Stack Web Development, spanning responsive UI design, RESTful service implementation, secure authentication, and relational database management."
    )
    add_body_paragraph(
        doc,
        "During the internship tenure, I received systematic hands-on training across HTML5, CSS3, JavaScript (ES6+), Bootstrap 5, Chart.js, Python 3, Flask, SQLAlchemy ORM, and MySQL. Regular programming assignments and mentor code reviews provided deep insight into the complete Software Development Life Cycle (SDLC)."
    )
    add_body_paragraph(
        doc,
        "As the capstone outcome of the internship, I designed and built the project titled \"Smart Expense Tracker with Analytics and Budget Alerts\". The application automates personal cash flow monitoring, visualizes multi-month financial trends, generates automated budget warning notifications, and provides linear run-rate projections to keep users within their financial targets."
    )

    add_custom_heading(doc, "1.1 Importance of Internship", level=2, space_before=12, space_after=6)
    add_body_paragraph(
        doc,
        "Internships are essential for engineering undergraduates as they bridge the gap between abstract academic concepts and concrete industry requirements. While academic curricula impart theoretical foundations in algorithms, data structures, and database management, industrial training demonstrates how these principles function together in production applications serving real users."
    )
    add_body_paragraph(
        doc,
        "Working in a professional software development environment allows students to master industry-standard version control systems (Git/GitHub), collaborative code organization, rigorous input sanitization, security protocols, and automated test automation frameworks (pytest). Furthermore, interacting with senior software architects and project mentors cultivates professional discipline, technical adaptability, and communication skills."
    )

    add_custom_heading(doc, "1.2 Objectives of Internship", level=2, space_before=12, space_after=6)
    add_bullet_point(doc, "Industry Exposure: ", "To gain practical understanding of the professional IT corporate environment, coding conventions, and software engineering standards.")
    add_bullet_point(doc, "Full Stack Mastery: ", "To master Python Full Stack Development encompassing HTML5, CSS3, JavaScript, Bootstrap 5, Chart.js, Python Flask, and MySQL.")
    add_bullet_point(doc, "Secure Architectural Practices: ", "To implement session authentication, Werkzeug password hashing, CSRF defenses, and brute-force protection.")
    add_bullet_point(doc, "Financial Accuracy: ", "To apply Python Decimal precision and MySQL DECIMAL types to ensure error-free financial computations.")
    add_bullet_point(doc, "Real-Time Project Delivery: ", "To design, develop, test, and document the Smart Expense Tracker with Analytics and Budget Alerts application.")
    add_bullet_point(doc, "Automated Software Quality Assurance: ", "To build comprehensive unit and integration test suites using pytest to achieve 100% test pass rates.")

    add_custom_heading(doc, "1.3 Scope of Full Stack Web Development", level=2, space_before=12, space_after=6)
    add_body_paragraph(
        doc,
        "Full Stack Development continues to be one of the most sought-after competencies in the global technology sector. Organizations across banking, financial technology (FinTech), healthcare, logistics, and e-commerce require versatile developers capable of designing responsive, accessible client interfaces while engineering robust, scalable server-side APIs and relational databases."
    )
    add_body_paragraph(
        doc,
        "Python and Flask have emerged as an enterprise-grade standard for rapid, secure, and maintainable web applications. The lightweight nature of Flask combined with the power of SQLAlchemy ORM enables engineers to build microservices, financial ledger systems, and data analytics dashboards with minimal overhead and maximum developer productivity."
    )

    add_custom_heading(doc, "1.4 Benefits of Full Stack Development", level=2, space_before=12, space_after=6)
    add_bullet_point(doc, "End-to-End Ownership: ", "Full stack developers understand both client-side user experience and server-side business logic, reducing inter-team friction.")
    add_bullet_point(doc, "Enhanced Problem Solving: ", "Familiarity with database queries, API request/response lifecycles, and UI state enables faster debugging and optimization.")
    add_bullet_point(doc, "High Industry Demand: ", "Enterprises actively recruit full-stack engineers for diverse roles including Software Engineer, Python Developer, and Backend Architect.")
    add_bullet_point(doc, "Agile Adaptability: ", "Enables rapid prototyping and seamless evolution of web platforms to meet changing consumer and enterprise needs.")

    add_custom_heading(doc, "1.5 Learning Outcomes", level=2, space_before=12, space_after=6)
    add_body_paragraph(
        doc,
        "The 30-day internship at CodeBind Technologies resulted in tangible, measurable learning outcomes:"
    )
    add_bullet_point(doc, "Frontend Proficiency: ", "Engineered accessible, responsive layouts using HTML5, Bootstrap 5, and Chart.js data visualizations.")
    add_bullet_point(doc, "Backend Engineering: ", "Built modular Flask applications utilizing the Application Factory pattern, Blueprints, and RESTful routing.")
    add_bullet_point(doc, "Database Architecture: ", "Designed normalized MySQL relational schemas with foreign key CASCADE constraints, indexes, and parameterized queries.")
    add_bullet_point(doc, "Security Implementation: ", "Integrated password hashing, CSRF validation, login rate throttling, and CSV formula injection mitigations.")
    add_bullet_point(doc, "Testing & Quality Assurance: ", "Authored 36 automated test cases in pytest validating authentication, CRUD, edge cases, leap years, and user data isolation.")

    doc.add_page_break()

    # -------------------------------------------------------------
    # CHAPTER II: COMPANY PROFILE
    # -------------------------------------------------------------
    add_custom_heading(doc, "CHAPTER II\nCOMPANY PROFILE", level=1, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=18, space_after=18)

    add_custom_heading(doc, "2.1 Introduction", level=2, space_before=12, space_after=6)
    add_body_paragraph(
        doc,
        "CodeBind Technologies is an ISO 9001:2015 certified premier software development and corporate technical training company headquartered in Chennai, Tamil Nadu, India. With extensive industry presence spanning over a decade, CodeBind Technologies delivers innovative, customized, and scalable software solutions across diverse business domains, including enterprise resource planning (ERP), financial systems, web applications, and mobile software solutions."
    )
    add_body_paragraph(
        doc,
        "In addition to software consultancy and commercial application development, CodeBind Technologies is renowned for its industry-aligned training programs, corporate mentorship, and technical internships. The organization is committed to bridging the gap between collegiate education and software industry demands by training aspiring engineering students on modern full-stack frameworks, cloud architectures, and data engineering tools."
    )

    add_custom_heading(doc, "2.2 Company History", level=2, space_before=12, space_after=6)
    add_body_paragraph(
        doc,
        "CodeBind Technologies was established with the core vision of empowering businesses through digital transformation while nurturing engineering talent. Beginning with commercial web development and custom desktop business applications, the organization rapidly expanded its footprint into cloud computing, mobile application engineering, and enterprise software solutions. Today, CodeBind Technologies operates dedicated software development centers in Chennai, Trichy, and Coimbatore, serving domestic and international clients."
    )

    add_custom_heading(doc, "2.3 Vision and Mission", level=2, space_before=12, space_after=6)
    add_body_paragraph(
        doc,
        "Vision: To become a globally distinguished technology provider and software incubation hub that delivers reliable, innovative, and user-centric software solutions, driving sustainable digital growth and technical empowerment.",
        bold_prefix="Corporate Vision: "
    )
    add_body_paragraph(
        doc,
        "Mission: To deliver cost-effective, high-quality, and robust software applications by leveraging modern programming paradigms, best engineering practices, and strict quality assurance standards, while equipping the next generation of software engineers with hands-on industrial competencies.",
        bold_prefix="Corporate Mission: "
    )

    add_custom_heading(doc, "2.4 Core Values", level=2, space_before=12, space_after=6)
    add_bullet_point(doc, "Customer Centricity: ", "Designing software solutions that solve real business problems with measurable impact.")
    add_bullet_point(doc, "Technological Innovation: ", "Constantly updating technology stacks to embrace cutting-edge frameworks and languages.")
    add_bullet_point(doc, "Integrity & Ethics: ", "Upholding complete transparency, robust data protection, and professional coding standards.")
    add_bullet_point(doc, "Quality Excellence: ", "Delivering defect-free software verified through automated test suites and continuous reviews.")
    add_bullet_point(doc, "Continuous Learning: ", "Providing an active learning environment where students and professionals can excel.")

    add_custom_heading(doc, "2.5 Services Offered", level=2, space_before=12, space_after=6)
    add_bullet_point(doc, "Custom Web Application Development: ", "Designing scalable, multi-tier web platforms using Python, Flask, Django, and Java.")
    add_bullet_point(doc, "Mobile Application Development: ", "Building high-performance native and cross-platform Android and iOS applications.")
    add_bullet_point(doc, "Database & Cloud Consulting: ", "Architecting normalized relational schemas, cloud migrations, and REST APIs.")
    add_bullet_point(doc, "Software Quality Assurance: ", "Executing manual, automated, functional, and vulnerability testing.")
    add_bullet_point(doc, "Corporate & Student Technical Training: ", "Conducting hands-on internship programs across Full Stack, AI, and Cloud.")

    add_custom_heading(doc, "2.6 Technologies Offered", level=2, space_before=12, space_after=6)
    add_body_paragraph(
        doc,
        "CodeBind Technologies deploys industry-standard modern stacks including Python, Flask, Django, Java, Spring Boot, MySQL, PostgreSQL, JavaScript, React, Angular, Bootstrap, AWS Cloud, Docker, Git, and pytest."
    )

    add_custom_heading(doc, "2.7 Organizational Structure", level=2, space_before=12, space_after=6)
    add_body_paragraph(
        doc,
        "Managing Director  →  Operations Director  →  Project Managers  →  Technical Leads & Architects  →  Full Stack Software Engineers  →  Quality Assurance Engineers  →  Technical Mentors  →  Interns & Trainees."
    )

    doc.add_page_break()

    # -------------------------------------------------------------
    # CHAPTER III: FUNCTIONING OF DEPARTMENTS
    # -------------------------------------------------------------
    add_custom_heading(doc, "CHAPTER III\nFUNCTIONING OF VARIOUS DEPARTMENTS", level=1, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=18, space_after=18)
    add_body_paragraph(
        doc,
        "During my internship at CodeBind Technologies, I observed how diverse organizational departments function cohesively in an IT company to deliver software projects on schedule and within client specifications."
    )
    add_custom_heading(doc, "3.1 Human Resources Department", level=2, space_before=12, space_after=6)
    add_body_paragraph(
        doc,
        "The HR department handles recruitment, onboarding, student internship facilitation, attendance tracking, and performance reviews. They conducted our initial corporate orientation and ensured smooth coordination with mentors."
    )
    add_custom_heading(doc, "3.2 Software Development & Engineering Department", level=2, space_before=12, space_after=6)
    add_body_paragraph(
        doc,
        "The core engineering wing is responsible for translating business requirements into technical system architecture, writing maintainable backend code, integrating databases, and deploying RESTful APIs."
    )
    add_custom_heading(doc, "3.3 Web Design & Frontend Engineering Department", level=2, space_before=12, space_after=6)
    add_body_paragraph(
        doc,
        "This department designs user interfaces, establishes design systems (typography, color palettes, responsive cards), and optimizes client-side scripting for maximum responsiveness and browser compatibility."
    )
    add_custom_heading(doc, "3.4 Quality Assurance & Testing Department", level=2, space_before=12, space_after=6)
    add_body_paragraph(
        doc,
        "The QA division performs functional testing, integration testing, boundary validation, and automated regression testing. They review code for potential security flaws like SQL injection and CSRF vulnerabilities."
    )
    add_custom_heading(doc, "3.5 Project Management Department", level=2, space_before=12, space_after=6)
    add_body_paragraph(
        doc,
        "Project managers utilize Agile workflows to define sprint milestones, allocate technical resources, conduct daily stand-up reviews, and ensure timely project deliverables."
    )
    add_custom_heading(doc, "3.6 Training & Research Department", level=2, space_before=12, space_after=6)
    add_body_paragraph(
        doc,
        "This division develops training curricula, guides student interns on live project implementations, conducts coding workshops, and evaluates weekly technical milestones."
    )

    doc.add_page_break()

    # -------------------------------------------------------------
    # CHAPTER IV: SUMMER INTERNSHIP TRAINING
    # -------------------------------------------------------------
    add_custom_heading(doc, "CHAPTER IV\nSUMMER INTERNSHIP TRAINING", level=1, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=18, space_after=18)
    add_body_paragraph(
        doc,
        "The Summer Internship Training at CodeBind Technologies was conducted over 30 days (06.06.2026 to 03.07.2026). The curriculum combined conceptual lectures with intensive laboratory programming, live mentor code reviews, and project implementation."
    )
    add_custom_heading(doc, "4.1 Training Methodology", level=2, space_before=12, space_after=6)
    add_body_paragraph(
        doc,
        "CodeBind Technologies follows an active project-driven pedagogy. Each theoretical topic was paired with immediate hands-on coding exercises. Mentors encouraged independent problem-solving while providing code reviews and best-practice recommendations."
    )
    add_custom_heading(doc, "4.2 Technical Skills Acquired", level=2, space_before=12, space_after=6)
    add_bullet_point(doc, "Python 3 & Flask Framework: ", "Mastered WSGI application factories, Blueprints, Jinja2 templating, and REST API design.")
    add_bullet_point(doc, "Database & ORM: ", "Engineered MySQL schemas, managed relational mappings via SQLAlchemy, and performed parameterized queries.")
    add_bullet_point(doc, "Frontend UI & Analytics: ", "Constructed responsive dashboards with Bootstrap 5 and Chart.js dynamic visual representations.")
    add_bullet_point(doc, "Web Security Engineering: ", "Configured CSRF token verification, Werkzeug password hashing, and login rate throttling.")
    add_bullet_point(doc, "Financial Accuracy: ", "Employed Python Decimal arithmetic to guarantee zero floating-point calculation errors.")
    add_bullet_point(doc, "Automated Testing: ", "Engineered 36 automated unit and integration tests using pytest, covering edge cases and isolation.")

    add_custom_heading(doc, "4.3 Challenges Faced and Solutions", level=2, space_before=12, space_after=6)
    add_body_paragraph(
        doc,
        "1. Floating-Point Rounding Errors: Standard binary floats introduce rounding inaccuracies in financial sums. Solution: Transitioned to Python's Decimal library and MySQL DECIMAL(12, 2) columns.",
        bold_prefix="Challenge 1: "
    )
    add_body_paragraph(
        doc,
        "2. Alert Notification Spamming: Dashboard refreshes originally risked regenerating duplicate threshold alerts. Solution: Implemented database unique constraints and deduplication queries checking user_id, category, month, year, and alert_type.",
        bold_prefix="Challenge 2: "
    )
    add_body_paragraph(
        doc,
        "3. CSV Formula Injection: Malicious user inputs starting with =, +, -, or @ could trigger spreadsheet execution upon export. Solution: Created an RFC 4180 sanitizer function prefixing risky characters with a single quote.",
        bold_prefix="Challenge 3: "
    )

    doc.add_page_break()

    # -------------------------------------------------------------
    # CHAPTER V: PROJECT WORK
    # -------------------------------------------------------------
    add_custom_heading(doc, "CHAPTER V\nPROJECT WORK:\nSMART EXPENSE TRACKER WITH ANALYTICS AND BUDGET ALERTS", level=1, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=18, space_after=18)

    add_custom_heading(doc, "5.1 Project Overview", level=2, space_before=12, space_after=6)
    add_body_paragraph(
        doc,
        "The \"Smart Expense Tracker with Analytics and Budget Alerts\" is a full-stack personal finance web application designed to help users systematically monitor income and expenditures, enforce monthly category budgets, visualize financial health via Chart.js, receive automated budget threshold notifications, calculate explainable month-end spending forecasts, and achieve personal savings goals."
    )
    add_body_paragraph(
        doc,
        "The application is engineered specifically for Indian users, featuring Indian Rupee (₹) formatting (Lakhs and Crores, e.g., ₹1,50,000.00), calendar-aware period calculations (leap years, 28-31 day variations), and the Asia/Kolkata default timezone."
    )

    add_custom_heading(doc, "5.1.1 Software Requirements", level=2, space_before=12, space_after=6)
    req_tbl = doc.add_table(rows=1, cols=2)
    req_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    rc = req_tbl.rows[0].cells
    rc[0].width = Inches(2.5)
    rc[1].width = Inches(4.0)
    rc[0].paragraphs[0].add_run("SOFTWARE / TOOL").bold = True
    rc[1].paragraphs[0].add_run("PURPOSE / ROLE IN SYSTEM").bold = True
    for x in rc:
        x.paragraphs[0].runs[0].font.name = 'Times New Roman'
        set_cell_background(x, "E2E8F0")

    req_data = [
        ("Python 3.13", "Primary Backend Programming Language"),
        ("Flask 3.1", "Web Application Microframework & REST Routing"),
        ("Flask-SQLAlchemy", "Object Relational Mapping (ORM) & Database Operations"),
        ("Flask-Login", "User Session Management & Route Protection"),
        ("Flask-WTF", "Cross-Site Request Forgery (CSRF) Protection"),
        ("MySQL 8+ / SQLite", "Relational Database Storage Engine"),
        ("HTML5, CSS3, JavaScript", "Client-Side User Interface & Event Logic"),
        ("Bootstrap 5.3", "Responsive SaaS Financial Dashboard Layouts"),
        ("Chart.js 4.4", "Interactive Doughnut, Bar, and Line Graph Visualizations"),
        ("pytest 9.1", "Automated Unit, Integration, and Security Test Suite"),
        ("Visual Studio Code", "Source Code Editor and Development Environment"),
        ("Windows 11 / PowerShell", "Target Operating System and Terminal Execution Shell")
    ]
    for rd in req_data:
        r = req_tbl.add_row()
        r.cells[0].paragraphs[0].add_run(rd[0]).font.name = 'Times New Roman'
        r.cells[0].paragraphs[0].runs[0].bold = True
        r.cells[1].paragraphs[0].add_run(rd[1]).font.name = 'Times New Roman'
        for cell in r.cells:
            cell.paragraphs[0].runs[0].font.size = Pt(10.5)
            set_cell_margins(cell, top=50, bottom=50, left=80, right=80)

    add_custom_heading(doc, "5.2 Relational Database Schema Design", level=2, space_before=14, space_after=6)
    add_body_paragraph(
        doc,
        "The application employs a normalized MySQL relational schema. Cascade constraints ensure data integrity, while indexes optimize query performance."
    )

    # Database Tables
    add_body_paragraph(doc, "Table 5.2: Users Table (stores credentials & profile)", bold_prefix="Table 5.2: ")
    u_tbl = doc.add_table(rows=1, cols=3)
    u_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    uc = u_tbl.rows[0].cells
    uc[0].paragraphs[0].add_run("Column Name").bold = True
    uc[1].paragraphs[0].add_run("Data Type").bold = True
    uc[2].paragraphs[0].add_run("Description").bold = True
    for x in uc:
        x.paragraphs[0].runs[0].font.name = 'Times New Roman'
        set_cell_background(x, "E2E8F0")
    for row in [
        ("id", "INT AUTO_INCREMENT", "Primary Key, Unique User Identifier"),
        ("name", "VARCHAR(100)", "Full Name of User"),
        ("email", "VARCHAR(120)", "Unique Email Address (Indexed for Login)"),
        ("password_hash", "VARCHAR(255)", "Secure PBKDF2/Werkzeug Password Hash"),
        ("currency", "VARCHAR(10)", "Default Currency Code (INR)"),
        ("created_at", "DATETIME", "Account Registration Timestamp")
    ]:
        r = u_tbl.add_row()
        for i, val in enumerate(row):
            r.cells[i].paragraphs[0].add_run(val).font.name = 'Times New Roman'
            r.cells[i].paragraphs[0].runs[0].font.size = Pt(10)
            set_cell_margins(r.cells[i], top=40, bottom=40, left=60, right=60)

    doc.add_paragraph().paragraph_format.space_before = Pt(8)
    add_body_paragraph(doc, "Table 5.3: Transactions Table (stores income & expense records)", bold_prefix="Table 5.3: ")
    t_tbl = doc.add_table(rows=1, cols=3)
    t_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tc = t_tbl.rows[0].cells
    tc[0].paragraphs[0].add_run("Column Name").bold = True
    tc[1].paragraphs[0].add_run("Data Type").bold = True
    tc[2].paragraphs[0].add_run("Description").bold = True
    for x in tc:
        x.paragraphs[0].runs[0].font.name = 'Times New Roman'
        set_cell_background(x, "E2E8F0")
    for row in [
        ("id", "INT AUTO_INCREMENT", "Primary Key, Transaction Identifier"),
        ("user_id", "INT", "Foreign Key referencing users(id) ON DELETE CASCADE"),
        ("transaction_type", "VARCHAR(10)", "Type: 'INCOME' or 'EXPENSE' (CHECK constraint)"),
        ("amount", "DECIMAL(12,2)", "Monetary Amount (CHECK amount > 0)"),
        ("category", "VARCHAR(50)", "Category (Food, Shopping, Salary, Travel, etc.)"),
        ("transaction_date", "DATE", "Calendar Date of Transaction (Indexed)"),
        ("payment_method", "VARCHAR(30)", "Method: Cash, UPI, Debit Card, Credit Card, Bank Transfer"),
        ("description", "VARCHAR(255)", "Optional Description or Merchant Note")
    ]:
        r = t_tbl.add_row()
        for i, val in enumerate(row):
            r.cells[i].paragraphs[0].add_run(val).font.name = 'Times New Roman'
            r.cells[i].paragraphs[0].runs[0].font.size = Pt(10)
            set_cell_margins(r.cells[i], top=40, bottom=40, left=60, right=60)

    doc.add_page_break()

    add_body_paragraph(doc, "Table 5.4: Budgets Table (monthly category limits)", bold_prefix="Table 5.4: ")
    b_tbl = doc.add_table(rows=1, cols=3)
    b_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    bc = b_tbl.rows[0].cells
    bc[0].paragraphs[0].add_run("Column Name").bold = True
    bc[1].paragraphs[0].add_run("Data Type").bold = True
    bc[2].paragraphs[0].add_run("Description").bold = True
    for x in bc:
        x.paragraphs[0].runs[0].font.name = 'Times New Roman'
        set_cell_background(x, "E2E8F0")
    for row in [
        ("id", "INT AUTO_INCREMENT", "Primary Key, Budget Identifier"),
        ("user_id", "INT", "Foreign Key referencing users(id) ON DELETE CASCADE"),
        ("category", "VARCHAR(50)", "Expense Category Target"),
        ("amount_limit", "DECIMAL(12,2)", "Monthly Spending Limit (CHECK amount_limit > 0)"),
        ("budget_month", "INT", "Month (1-12)"),
        ("budget_year", "INT", "Calendar Year (e.g., 2026)")
    ]:
        r = b_tbl.add_row()
        for i, val in enumerate(row):
            r.cells[i].paragraphs[0].add_run(val).font.name = 'Times New Roman'
            r.cells[i].paragraphs[0].runs[0].font.size = Pt(10)
            set_cell_margins(r.cells[i], top=40, bottom=40, left=60, right=60)

    doc.add_paragraph().paragraph_format.space_before = Pt(8)
    add_body_paragraph(doc, "Table 5.5: Alerts Table (automated threshold warning notifications)", bold_prefix="Table 5.5: ")
    a_tbl = doc.add_table(rows=1, cols=3)
    a_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    ac = a_tbl.rows[0].cells
    ac[0].paragraphs[0].add_run("Column Name").bold = True
    ac[1].paragraphs[0].add_run("Data Type").bold = True
    ac[2].paragraphs[0].add_run("Description").bold = True
    for x in ac:
        x.paragraphs[0].runs[0].font.name = 'Times New Roman'
        set_cell_background(x, "E2E8F0")
    for row in [
        ("id", "INT AUTO_INCREMENT", "Primary Key, Alert Identifier"),
        ("user_id", "INT", "Foreign Key referencing users(id) ON DELETE CASCADE"),
        ("budget_id", "INT", "Nullable Foreign Key referencing budgets(id)"),
        ("category", "VARCHAR(50)", "Expense Category"),
        ("alert_type", "VARCHAR(30)", "Type: WARNING_80, LIMIT_REACHED_100, CRITICAL_120"),
        ("message", "TEXT", "Clear User Notification Text"),
        ("threshold_percentage", "DECIMAL(5,2)", "Percentage Breached (80.00, 100.00, 120.00)"),
        ("status", "VARCHAR(10)", "Read State: 'unread' or 'read'")
    ]:
        r = a_tbl.add_row()
        for i, val in enumerate(row):
            r.cells[i].paragraphs[0].add_run(val).font.name = 'Times New Roman'
            r.cells[i].paragraphs[0].runs[0].font.size = Pt(10)
            set_cell_margins(r.cells[i], top=40, bottom=40, left=60, right=60)

    add_custom_heading(doc, "5.3 Core Functional Modules", level=2, space_before=14, space_after=6)
    add_body_paragraph(
        doc,
        "1. Authentication & Security Module: Employs Flask-Login for secure sessions, Werkzeug password hashing, Flask-WTF CSRF tokens on forms and AJAX headers, and session-based brute-force login throttling (locks out after 5 consecutive failed attempts for 5 minutes).",
        bold_prefix="Module 1: "
    )
    add_body_paragraph(
        doc,
        "2. Transaction CRUD & Ledger: Allows users to record, update, filter, search, and delete income and expense records. Real-time updates automatically recalculate monthly totals and sync budget alert thresholds.",
        bold_prefix="Module 2: "
    )
    add_body_paragraph(
        doc,
        "3. Monthly Category Budgets: Users establish category budgets. The system tracks actual spending strictly from EXPENSE records (ignoring income), calculating remaining balances and percentage used with visual status badges.",
        bold_prefix="Module 3: "
    )
    add_body_paragraph(
        doc,
        "4. Automated Threshold Alert Engine: When spending reaches 80%, a warning alert is triggered; at 100%, a budget limit reached alert fires; and at 120%, a critical overspending alert is dispatched. Database unique constraints prevent duplicate alerts for the same event, while transaction deletions automatically reconcile and clear inactive unread warnings.",
        bold_prefix="Module 4: "
    )
    add_body_paragraph(
        doc,
        "5. Financial Dashboard & Chart.js: Presents 6 live metrics (Total Income, Total Expenses, Net Balance, Savings Rate, Monthly Budget, Budget Remaining), accompanied by Doughnut charts, Income vs. Expense Bars, and 6-Month Trend lines.",
        bold_prefix="Module 5: "
    )
    add_body_paragraph(
        doc,
        "6. Month-End Expense Linear Forecasting: Implements an explainable run-rate velocity formula: Projected = (Recorded Expenses / Elapsed Days) * Days in Month. Compares projected totals against budgets and provides an early-month volatility disclaimer.",
        bold_prefix="Module 6: "
    )
    add_body_paragraph(
        doc,
        "7. Savings Goals Milestones: Enables users to define financial targets, track progress percentages, and automatically calculates required monthly savings rates based on calendar target dates.",
        bold_prefix="Module 7: "
    )
    add_body_paragraph(
        doc,
        "8. Reports & Protected CSV Export: Exports filtered transactions and monthly financial summaries with formula injection defenses, prepending a single quote to risky characters.",
        bold_prefix="Module 8: "
    )

    add_custom_heading(doc, "5.4 System Evaluation & Test Results", level=2, space_before=14, space_after=6)
    add_body_paragraph(
        doc,
        "The system was thoroughly tested using an automated test suite developed in pytest. A total of 36 automated unit, integration, and security tests were authored, covering password hashing, duplicate email rejection, route protection, transaction CRUD, user data isolation, budget calculations, 80%/100%/120% alert thresholds, alert deduplication, alert reconciliation on deletion, month boundaries, leap years, zero-income division guards, CSV formula injection sanitization, and brute-force login throttling."
    )
    add_body_paragraph(
        doc,
        "All 36 test cases executed with a 100% pass rate in 21.71 seconds, validating the functional stability, security, and mathematical precision of the application.",
        bold_prefix="Automated Test Outcome: "
    )

    doc.add_page_break()

    # -------------------------------------------------------------
    # CHAPTER VI: CONCLUSION & FUTURE ENHANCEMENTS
    # -------------------------------------------------------------
    add_custom_heading(doc, "CHAPTER VI\nCONCLUSION & FUTURE ENHANCEMENTS", level=1, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=18, space_after=18)

    add_custom_heading(doc, "6.1 Conclusion", level=2, space_before=12, space_after=6)
    add_body_paragraph(
        doc,
        "The \"Smart Expense Tracker with Analytics and Budget Alerts\" was successfully designed, developed, tested, and demonstrated as part of the Summer Internship at CodeBind Technologies, Chennai. The application achieves all intended functional and technical objectives, replacing chaotic manual expense tracking with a structured, automated, and secure digital personal finance platform."
    )
    add_body_paragraph(
        doc,
        "By harnessing Python 3, Flask, SQLAlchemy ORM, MySQL, Bootstrap 5, and Chart.js, the system delivers high performance, mathematical accuracy via Python Decimal, intuitive visualizations, and real-time budget threshold warnings. The strict implementation of security measures—including password hashing, CSRF protection, brute-force rate throttling, and CSV formula injection mitigations—ensures enterprise-grade user data protection."
    )
    add_body_paragraph(
        doc,
        "The internship training at CodeBind Technologies proved to be an immensely valuable learning journey. It enriched my full-stack programming competencies, database architecture skills, software testing discipline, and understanding of the complete Software Development Life Cycle, providing a solid foundation for my academic final-year project and future career in the software engineering industry."
    )

    add_custom_heading(doc, "6.2 Future Enhancements", level=2, space_before=12, space_after=6)
    add_bullet_point(doc, "OCR Bill & Receipt Scanning: ", "Integrating optical character recognition (Tesseract OCR / AI Vision) to automatically scan printed receipts and extract amount, merchant, and date.")
    add_bullet_point(doc, "Account Aggregator Integration: ", "Connecting with RBI-approved Account Aggregator frameworks to permit secure, read-only automated transaction feeds.")
    add_bullet_point(doc, "Cross-Platform Mobile Application: ", "Developing a companion mobile client using Flutter or React Native for on-the-go offline expense entry.")
    add_bullet_point(doc, "Machine Learning Predictive Models: ", "Enhancing linear forecasting with seasonal ARIMA and regression models to predict future category-specific spending trends.")
    add_bullet_point(doc, "SMS & Push Notifications: ", "Adding Web Push and SMS notifications via Twilio or Firebase to alert users immediately when budget thresholds are reached.")

    # Save document
    output_path = r"C:\Users\Admin\.gemini\antigravity\scratch\smart-expense-tracker\Haripriya_Summer_Internship_Report.docx"
    doc.save(output_path)
    print(f"[SUCCESS] Internship Report successfully generated at: {output_path}")


if __name__ == '__main__':
    create_report()
