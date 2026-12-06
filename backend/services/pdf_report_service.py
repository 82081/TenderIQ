from datetime import datetime
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether,
)


# --------------------------------------------------
# TENDERIQ CORPORATE COLOR THEME
# --------------------------------------------------

NAVY = colors.HexColor("#163A63")
BLUE = colors.HexColor("#2463A6")
LIGHT_BLUE = colors.HexColor("#EAF2FA")
PALE_BLUE = colors.HexColor("#F4F8FC")
DARK = colors.HexColor("#263445")
GREY = colors.HexColor("#64748B")
GREEN = colors.HexColor("#16804A")
ORANGE = colors.HexColor("#B76E00")
BORDER = colors.HexColor("#D7E0EA")


# --------------------------------------------------
# TEXT FORMATTING
# --------------------------------------------------

def safe_text(value):
    """Convert values to safely displayable PDF text."""

    if value is None:
        return "Not available"

    text = str(value)

    for old, new in (
        ("&", "&amp;"),
        ("<", "&lt;"),
        (">", "&gt;"),
    ):
        text = text.replace(old, new)

    return text


def clean_display_value(value):
    """Remove an unnecessary trailing period from a display value."""

    if value is None:
        return "Not available"

    text = str(value).strip()

    if text.endswith("."):
        text = text[:-1].rstrip()

    return text


def format_status(status):
    """Convert internal status codes into readable report labels."""

    status_labels = {
        "verified_match": "Verified Match",
        "needs_review": "Needs Review",
    }

    return status_labels.get(
        status,
        str(status or "Not available"),
    )


def make_paragraph(value, style):
    return Paragraph(safe_text(value), style)


# --------------------------------------------------
# PDF STYLES
# --------------------------------------------------

def make_styles():
    """Create compact and consistent PDF typography styles."""

    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="ReportTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=24,
        leading=28,
        textColor=NAVY,
        alignment=TA_LEFT,
        spaceAfter=5,
    ))

    styles.add(ParagraphStyle(
        name="ReportSubtitle",
        parent=styles["Normal"],
        fontSize=9,
        leading=12,
        textColor=GREY,
        spaceAfter=8,
    ))

    styles.add(ParagraphStyle(
        name="SectionHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=15,
        textColor=NAVY,
        spaceBefore=8,
        spaceAfter=5,
        keepWithNext=True,
    ))

    styles.add(ParagraphStyle(
        name="BodySmall",
        parent=styles["BodyText"],
        fontSize=7.5,
        leading=10,
        textColor=DARK,
        spaceAfter=2,
    ))

    styles.add(ParagraphStyle(
        name="Cell",
        parent=styles["BodyText"],
        fontSize=7.2,
        leading=9,
        textColor=DARK,
        wordWrap="CJK",
    ))

    styles.add(ParagraphStyle(
        name="CellHeader",
        parent=styles["BodyText"],
        fontName="Helvetica-Bold",
        fontSize=7.2,
        leading=9,
        textColor=colors.white,
        wordWrap="CJK",
    ))

    styles.add(ParagraphStyle(
        name="SmallMuted",
        parent=styles["BodyText"],
        fontSize=6.8,
        leading=9,
        textColor=GREY,
    ))

    return styles


# --------------------------------------------------
# TABLE AND SECTION HELPERS
# --------------------------------------------------

def add_section(story, title, styles):
    story.append(
        Paragraph(title, styles["SectionHeading"])
    )


def make_table(data, widths, header=True):
    """Create a compact styled table with repeating headers."""

    table = Table(
        data,
        colWidths=widths,
        repeatRows=1 if header else 0,
        hAlign="LEFT",
    )

    commands = [
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]

    if header:
        commands.extend([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ])

        if len(data) > 1:
            commands.append((
                "ROWBACKGROUNDS",
                (0, 1),
                (-1, -1),
                [colors.white, PALE_BLUE],
            ))

    table.setStyle(TableStyle(commands))

    return table


# --------------------------------------------------
# PAGE HEADER AND FOOTER
# --------------------------------------------------

def draw_page(canvas, document):
    """Draw consistent header and footer on every page."""

    canvas.saveState()

    width, height = A4

    canvas.setFillColor(NAVY)
    canvas.rect(
        0,
        height - 9 * mm,
        width,
        9 * mm,
        fill=1,
        stroke=0,
    )

    canvas.setFont("Helvetica-Bold", 8)
    canvas.setFillColor(colors.white)

    canvas.drawString(
        18 * mm,
        height - 6 * mm,
        "TENDERIQ",
    )

    canvas.setStrokeColor(BORDER)

    canvas.line(
        18 * mm,
        15 * mm,
        width - 18 * mm,
        15 * mm,
    )

    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(GREY)

    canvas.drawString(
        18 * mm,
        10 * mm,
        "TenderIQ | Automated Tender Analysis",
    )

    canvas.drawRightString(
        width - 18 * mm,
        10 * mm,
        f"Page {document.page}",
    )

    canvas.restoreState()


# --------------------------------------------------
# MAIN PDF REPORT GENERATOR
# --------------------------------------------------

def generate_pdf_report(report: dict) -> BytesIO:
    """
    Generate a professional PDF from a TenderIQ analysis report.

    Returns an in-memory PDF stream.
    """

    output = BytesIO()

    document = SimpleDocTemplate(
        output,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=15 * mm,
        bottomMargin=21 * mm,
        title="TenderIQ Tender Analysis Report",
        author="TenderIQ",
    )

    styles = make_styles()
    story = []

    boq_summary = report.get("boq_summary", {})
    amendment_summary = report.get("amendment_summary", {})
    technical_data = report.get("technical_requirements", {})
    documents = report.get("documents", {})

    # --------------------------------------------------
    # REPORT TITLE
    # --------------------------------------------------

    story.append(Spacer(1, 5 * mm))

    story.append(Paragraph(
        "Tender Analysis Report",
        styles["ReportTitle"],
    ))

    story.append(Paragraph(
        "Structured tender document analysis and amendment verification",
        styles["ReportSubtitle"],
    ))

    # --------------------------------------------------
    # 1. DOCUMENT INFORMATION
    # --------------------------------------------------

    add_section(story, "1. Document Information", styles)

    document_rows = [
        [
            make_paragraph("Document", styles["CellHeader"]),
            make_paragraph("Filename", styles["CellHeader"]),
        ],
        [
            make_paragraph("BOQ", styles["Cell"]),
            make_paragraph(documents.get("boq"), styles["Cell"]),
        ],
        [
            make_paragraph("Corrigendum", styles["Cell"]),
            make_paragraph(documents.get("corrigendum"), styles["Cell"]),
        ],
        [
            make_paragraph("Original Tender", styles["Cell"]),
            make_paragraph(documents.get("original_tender"), styles["Cell"]),
        ],
    ]

    story.append(make_table(
        document_rows,
        [42 * mm, 132 * mm],
    ))

    # --------------------------------------------------
    # 2. EXECUTIVE SUMMARY
    # --------------------------------------------------

    add_section(story, "2. Executive Summary", styles)

    summary_rows = [
        [
            make_paragraph("BOQ Items", styles["CellHeader"]),
            make_paragraph("Technical Fields", styles["CellHeader"]),
            make_paragraph("Amendments", styles["CellHeader"]),
            make_paragraph("Verified", styles["CellHeader"]),
            make_paragraph("Needs Review", styles["CellHeader"]),
        ],
        [
            make_paragraph(boq_summary.get("total_items", 0), styles["Cell"]),
            make_paragraph(
                technical_data.get("total_fields_extracted", 0),
                styles["Cell"],
            ),
            make_paragraph(
                amendment_summary.get("total_amendments", 0),
                styles["Cell"],
            ),
            make_paragraph(
                amendment_summary.get("verified_matches", 0),
                styles["Cell"],
            ),
            make_paragraph(
                amendment_summary.get("needs_review", 0),
                styles["Cell"],
            ),
        ],
    ]

    story.append(make_table(
        summary_rows,
        [35 * mm, 35 * mm, 32 * mm, 34 * mm, 38 * mm],
    ))

    story.append(Spacer(1, 3 * mm))

    story.append(Paragraph(
        "Verification confirms that extracted original values match "
        "their identified source values. It does not certify the "
        "engineering suitability of revised requirements.",
        styles["SmallMuted"],
    ))

    # --------------------------------------------------
    # 3. BOQ SECTION SUMMARY
    # --------------------------------------------------

    add_section(story, "3. BOQ Section Summary", styles)

    section_rows = [[
        make_paragraph("Section", styles["CellHeader"]),
        make_paragraph("Number of Items", styles["CellHeader"]),
    ]]

    for section, count in sorted(
        boq_summary.get("sections", {}).items()
    ):
        section_rows.append([
            make_paragraph(section, styles["Cell"]),
            make_paragraph(count, styles["Cell"]),
        ])

    story.append(make_table(
        section_rows,
        [80 * mm, 94 * mm],
    ))

    # --------------------------------------------------
    # 4. TECHNICAL REQUIREMENTS
    # --------------------------------------------------

    add_section(story, "4. Extracted Technical Requirements", styles)

    technical_rows = [[
        make_paragraph("Data Sheet", styles["CellHeader"]),
        make_paragraph("Parameter", styles["CellHeader"]),
        make_paragraph("Extracted Value", styles["CellHeader"]),
        make_paragraph("Source Page", styles["CellHeader"]),
    ]]

    for item in technical_data.get("requirements", []):
        source = item.get("source", {})

        technical_rows.append([
            make_paragraph(item.get("datasheet"), styles["Cell"]),
            make_paragraph(item.get("parameter"), styles["Cell"]),
            make_paragraph(item.get("value"), styles["Cell"]),
            make_paragraph(source.get("page"), styles["Cell"]),
        ])

    if len(technical_rows) > 1:
        story.append(make_table(
            technical_rows,
            [25 * mm, 45 * mm, 78 * mm, 26 * mm],
        ))
    else:
        story.append(Paragraph(
            "No technical requirements were extracted.",
            styles["BodySmall"],
        ))

    # --------------------------------------------------
    # 5. CORRIGENDUM COMPARISON
    # Natural page flow: no forced page break
    # --------------------------------------------------

    add_section(story, "5. Corrigendum Amendment Comparison", styles)

    comparison_rows = [[
        make_paragraph("Parameter", styles["CellHeader"]),
        make_paragraph("Original", styles["CellHeader"]),
        make_paragraph("Revised", styles["CellHeader"]),
        make_paragraph("Status", styles["CellHeader"]),
    ]]

    comparisons = report.get("comparison_details", [])

    for item in comparisons:
        comparison_rows.append([
            make_paragraph(item.get("parameter"), styles["Cell"]),
            make_paragraph(item.get("original_value"), styles["Cell"]),
            make_paragraph(
                clean_display_value(item.get("revised_value")),
                styles["Cell"],
            ),
            make_paragraph(
                format_status(item.get("verification_status")),
                styles["Cell"],
            ),
        ])

    if len(comparison_rows) > 1:
        story.append(make_table(
            comparison_rows,
            [43 * mm, 42 * mm, 42 * mm, 47 * mm],
        ))

    # --------------------------------------------------
    # 6. SOURCE EVIDENCE
    # --------------------------------------------------

    add_section(
        story,
        "6. Source Evidence and Affected BOQ Items",
        styles,
    )

    for index, item in enumerate(comparisons, start=1):
        source = item.get("amendment_source", {})
        datasheet_source = item.get("datasheet_source") or {}

        evidence_text = item.get("evidence", "")
        affected_items = item.get("affected_boq_items", [])

        details = [
            Paragraph(
                f"<b>{index}. {safe_text(item.get('parameter'))}</b>",
                styles["BodySmall"],
            ),
            Paragraph(
                f"Reference: {safe_text(item.get('reference'))}",
                styles["BodySmall"],
            ),
            Paragraph(
                "Verification: "
                f"{safe_text(format_status(item.get('verification_status')))}",
                styles["BodySmall"],
            ),
            Paragraph(
                "Corrigendum source page: "
                f"{safe_text(source.get('page'))}",
                styles["BodySmall"],
            ),
        ]

        if datasheet_source:
            details.append(Paragraph(
                "Original Data Sheet: "
                f"{safe_text(datasheet_source.get('sheet'))}, "
                f"page {safe_text(datasheet_source.get('page'))}",
                styles["BodySmall"],
            ))

        if affected_items:
            item_numbers = ", ".join(
                str(entry.get("item_no"))
                for entry in affected_items
            )

            details.append(Paragraph(
                f"Affected BOQ items: {safe_text(item_numbers)}",
                styles["BodySmall"],
            ))

        if evidence_text:
            details.append(Paragraph(
                f"Evidence: {safe_text(evidence_text)}",
                styles["BodySmall"],
            ))

        details.append(Spacer(1, 2 * mm))

        story.append(KeepTogether(details))

    # --------------------------------------------------
    # 7. REVIEW NOTICE
    # --------------------------------------------------

    add_section(story, "7. Review Notice", styles)

    story.append(Paragraph(
        safe_text(
            report.get(
                "review_notice",
                "Manual verification may be required.",
            )
        ),
        styles["BodySmall"],
    ))

    story.append(Spacer(1, 5 * mm))

    story.append(Paragraph(
        "Generated by TenderIQ | "
        + datetime.now().strftime("%d %B %Y, %H:%M"),
        styles["SmallMuted"],
    ))

    # --------------------------------------------------
    # BUILD PDF
    # --------------------------------------------------

    document.build(
        story,
        onFirstPage=draw_page,
        onLaterPages=draw_page,
    )

    output.seek(0)

    return output
