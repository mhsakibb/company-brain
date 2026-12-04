"""Generate the 20-document synthetic Northwind Labs corpus in ./corpus.

Meets AI_DEVELOPER_ASSESSMENT.pdf Section 5 requirements:
- 9 multi-page PDF documents
- 4 DOCX documents
- 2 spreadsheet/table documents (1 CSV + 1 XLSX)
- 2 PPTX presentation decks
- 2 scanned image-only PDFs for Docling OCR
- 1 second-language PDF document (Spanish)
Total: 20 documents.
"""

from __future__ import annotations

import csv
import html
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT_DIR = Path(__file__).resolve().parent.parent
CORPUS_DIR = ROOT_DIR / "corpus"


def _escape_pdf_text(text: str) -> str:
    safe = text.encode("latin-1", errors="replace").decode("latin-1")
    return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def write_pdf(path: Path, title: str, pages: list[list[str]]) -> None:
    """Write a valid multi-page PDF 1.4 file with clean readable lines."""
    objects: list[bytes] = []

    # Object 1: Catalog, Object 2: Pages (populated after page ids are known)
    objects.append(b"")  # placeholder 1
    objects.append(b"")  # placeholder 2

    # Object 3: Font Helvetica
    objects.append(
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"
    )
    # Object 4: Font Helvetica-Bold
    objects.append(
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>"
    )

    page_obj_ids: list[int] = []

    for page_idx, lines in enumerate(pages, start=1):
        stream_lines = [
            "BT",
            "/F2 13 Tf",
            "54 756 Td",
            f"({_escape_pdf_text(title)} - Page {page_idx}) Tj",
            "/F1 10 Tf",
            "0 -24 Td",
        ]
        for line in lines:
            stream_lines.append(f"({_escape_pdf_text(line)}) Tj")
            stream_lines.append("0 -15 Td")
        stream_lines.append("ET")
        stream_bytes = "\n".join(stream_lines).encode("latin-1")

        content_obj_id = len(objects) + 1
        objects.append(
            f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream"
        )

        page_obj_id = len(objects) + 1
        page_obj_ids.append(page_obj_id)
        objects.append(
            (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> "
                f"/Contents {content_obj_id} 0 R >>"
            ).encode("ascii")
        )

    kids_str = " ".join(f"{pid} 0 R" for pid in page_obj_ids)
    objects[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
    objects[1] = (
        f"<< /Type /Pages /Kids [{kids_str}] /Count {len(page_obj_ids)} >>"
    ).encode("ascii")

    pdf_parts = [b"%PDF-1.4\n"]
    offsets = [0]
    for obj_num, obj_body in enumerate(objects, start=1):
        offsets.append(sum(len(p) for p in pdf_parts))
        pdf_parts.append(f"{obj_num} 0 obj\n".encode("ascii"))
        pdf_parts.append(obj_body + b"\nendobj\n")

    xref_offset = sum(len(p) for p in pdf_parts)
    pdf_parts.append(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    pdf_parts.append(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        pdf_parts.append(f"{off:010d} 00000 n \n".encode("ascii"))

    pdf_parts.append(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF\n"
        ).encode("ascii")
    )
    path.write_bytes(b"".join(pdf_parts))


def write_scanned_pdf(path: Path, pages: list[list[str]]) -> None:
    """Render text lines onto raster images and save as an image-only PDF."""
    images: list[Image.Image] = []
    font = ImageFont.load_default()

    for page_lines in pages:
        img = Image.new("RGB", (1240, 1754), color=(252, 252, 250))
        draw = ImageDraw.Draw(img)
        y = 90
        for line in page_lines:
            draw.text((80, y), line, fill=(22, 24, 28), font=font)
            y += 34
        images.append(img)

    images[0].save(
        path,
        "PDF",
        resolution=150.0,
        save_all=True,
        append_images=images[1:],
    )


def write_docx(path: Path, title: str, sections: list[tuple[str, list[str]]]) -> None:
    """Write a minimal valid OOXML .docx document."""
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        "</Types>"
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="word/document.xml"/>'
        "</Relationships>"
    )

    paragraphs = [f"<w:p><w:r><w:t>{html.escape(title)}</w:t></w:r></w:p>"]
    for heading, lines in sections:
        paragraphs.append(f"<w:p><w:r><w:t>{html.escape(heading)}</w:t></w:r></w:p>")
        for line in lines:
            paragraphs.append(f"<w:p><w:r><w:t>{html.escape(line)}</w:t></w:r></w:p>")

    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{''.join(paragraphs)}<w:sectPr/></w:body></w:document>"
    )

    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("word/document.xml", document_xml)


def write_pptx(path: Path, slides: list[tuple[str, list[str]]]) -> None:
    """Write a minimal valid OOXML .pptx presentation."""
    override_slides = "".join(
        f'<Override PartName="/ppt/slides/slide{i}.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
        for i in range(1, len(slides) + 1)
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/ppt/presentation.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>'
        f"{override_slides}</Types>"
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="ppt/presentation.xml"/>'
        "</Relationships>"
    )
    prs_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        + "".join(
            f'<Relationship Id="rId{i}" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" '
            f'Target="slides/slide{i}.xml"/>'
            for i in range(1, len(slides) + 1)
        )
        + "</Relationships>"
    )
    sld_ids = "".join(
        f'<p:sldId id="{255 + i}" r:id="rId{i}"/>'
        for i in range(1, len(slides) + 1)
    )
    presentation_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
        f"<p:sldIdLst>{sld_ids}</p:sldIdLst>"
        '<p:sldSz cx="9144000" cy="6858000" type="screen4x3"/>'
        "</p:presentation>"
    )

    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("ppt/_rels/presentation.xml.rels", prs_rels)
        zf.writestr("ppt/presentation.xml", presentation_xml)

        for idx, (heading, bullets) in enumerate(slides, start=1):
            all_lines = [heading, *bullets]
            paras = "".join(
                f"<a:p><a:r><a:t>{html.escape(line)}</a:t></a:r></a:p>"
                for line in all_lines
            )
            slide_xml = (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
                'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
                "<p:cSld><p:spTree>"
                "<p:nvGrpSpPr><p:cNvPr id=\"1\" name=\"\"/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>"
                "<p:grpSpPr/>"
                "<p:sp><p:nvSpPr><p:cNvPr id=\"2\" name=\"TextBox\"/><p:cNvSpPr txBox=\"1\"/><p:nvPr/></p:nvSpPr>"
                f"<p:spPr/><p:txBody><a:bodyPr/><a:lstStyle/>{paras}</p:txBody></p:sp>"
                "</p:spTree></p:cSld></p:sld>"
            )
            zf.writestr(f"ppt/slides/slide{idx}.xml", slide_xml)


def write_csv(path: Path, rows: list[list[str]]) -> None:
    """Write UTF-8 CSV spreadsheet."""
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerows(rows)


def write_xlsx(path: Path, sheet_name: str, rows: list[list[str]]) -> None:
    """Write a minimal valid OOXML .xlsx workbook with inline strings."""
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        "</Types>"
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="xl/workbook.xml"/>'
        "</Relationships>"
    )
    wb_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
        'Target="worksheets/sheet1.xml"/>'
        "</Relationships>"
    )
    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<sheets><sheet name="{html.escape(sheet_name)}" sheetId="1" r:id="rId1"/></sheets>'
        "</workbook>"
    )

    row_xml_parts: list[str] = []
    for r_idx, row in enumerate(rows, start=1):
        cells = []
        for c_idx, val in enumerate(row):
            col = chr(ord("A") + c_idx)
            cells.append(
                f'<c r="{col}{r_idx}" t="inlineStr"><is><t>{html.escape(val)}</t></is></c>'
            )
        row_xml_parts.append(f'<row r="{r_idx}">{"".join(cells)}</row>')

    sheet_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f"<sheetData>{''.join(row_xml_parts)}</sheetData></worksheet>"
    )

    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/worksheets/sheet1.xml", sheet_xml)


def main() -> None:
    """Create all 20 synthetic Northwind Labs documents in ./corpus."""
    CORPUS_DIR.mkdir(parents=True, exist_ok=True)

    # 1-9: Standard multi-page PDFs
    pdf_specs: list[tuple[str, str, list[list[str]]]] = [
        (
            "01_travel_and_expense_policy.pdf",
            "Northwind Labs - Travel and Expense Policy (2025)",
            [
                ["Section 1: Overview", "Applies to all full-time Northwind Labs employees.", "Book travel 10 days before departure."],
                ["Section 2: Domestic Travel", "Economy airfare and rail are reimbursed at actual cost.", "Hotel cap: USD 220 per night."],
                ["Section 3: Regional Per Diem Table", "Region | Meals/Day | Lodging/Night", "North America | USD 95 | USD 220", "Europe | USD 95 | USD 240", "Asia-Pacific | USD 80 | USD 190"],
                ["Section 3.2: International Travel Reimbursement Limits", "The reimbursement limit is USD 1,200 per trip for international travel.", "A trip above this limit needs approval from your manager and the finance team before booking.", "Itemized receipts are required within 14 days of return."],
                ["Section 4: Non-Reimbursable Items", "Personal entertainment and airline upgrades without medical clearance are excluded."],
            ],
        ),
        (
            "02_onboarding_guide.pdf",
            "Northwind Labs - Engineering Onboarding Guide",
            [
                ["Day 1 Checklist", "1. Activate Google Workspace account.", "2. Enroll hardware 2FA security key.", "3. Read Security Policy 2025."],
                ["Week 1 Tool Access", "New hires request GitHub, Google Workspace, and VPN access through the IT Service Desk portal on Day 1.", "Hardware tokens are issued at the Security desk within 24 hours."],
                ["Contacts Table", "Team | Channel | Lead", "IT Helpdesk | #it-helpdesk | Tariq Hasan", "People Ops | #people-ops | Nadia Karim", "Security | #sec-ops | Samira Patel"],
            ],
        ),
        (
            "03_security_policy_2025.pdf",
            "Northwind Labs - Information Security Policy 2025",
            [
                ["Section 1: Access Control", "All internal repositories enforce SSO and hardware MFA.", "Least-privilege RBAC applies across production data."],
                ["Section 2: Lost or Stolen Devices", "Report a lost or stolen laptop to IT Support and Security Operations within 1 hour.", "Security immediately issues a remote device wipe, revokes active OAuth and VPN tokens, and rotates local SSH keys.", "File a local police report for off-site theft within 24 hours."],
                ["Section 3: Data Classification", "Classification | Examples | Storage", "Public | Blog posts | Website", "Internal | Policies & Notes | Company Brain", "Restricted | Compensation | Executive Vault"],
            ],
        ),
        (
            "04_remote_work_policy.pdf",
            "Northwind Labs - Hybrid & Remote Work Policy",
            [
                ["Core Hours", "Core collaboration window is 10:00 AM to 3:00 PM local hub time.", "Teams hold async standups on Tuesdays and Thursdays."],
                ["Home Office Stipend", "New employees receive a one-time USD 800 ergonomic equipment stipend.", "Monthly internet reimbursement is capped at USD 60 per month with receipt."],
            ],
        ),
        (
            "05_incident_response_runbook.pdf",
            "Northwind Labs - Production Incident Runbook",
            [
                ["Severity Levels", "SEV-1: Customer-facing outage (< 15 min response).", "SEV-2: Degraded search latency (< 1 hour response)."],
                ["Escalation Matrix", "Primary On-Call -> Platform Lead -> VP Engineering.", "Post-incident RCA must be published within 48 hours."],
            ],
        ),
        (
            "06_data_retention_schedule.pdf",
            "Northwind Labs - Data Retention & Audit Policy",
            [
                ["Retention Periods", "Record Type | Retention | Owner", "Invoices | 7 years | Finance", "Chat Logs | 18 months | IT Ops", "Access Audit | 3 years | Security"],
                ["Deletion Workflow", "Automated purge jobs run on the first Sunday of every quarter."],
            ],
        ),
        (
            "07_benefit_handbook_2025.pdf",
            "Northwind Labs - Employee Benefits Handbook",
            [
                ["Health & Wellness", "Medical, dental, and vision coverage starts on Day 1.", "Annual wellness allowance is USD 500 per employee."],
                ["Learning Budget", "Each engineer receives USD 1,500 annually for conferences, books, and certifications."],
            ],
        ),
        (
            "08_api_rate_limit_guidelines.pdf",
            "Northwind Labs - AI & LLM API Engineering Guidelines",
            [
                ["Free-Tier Guardrails", "All internal prototypes must handle HTTP 429 with exponential backoff and jitter.", "Cache embeddings keyed by SHA-256 content hash."],
                ["Provider Switching", "Use PROVIDER=gemini|groq|openrouter in .env so fallback takes zero code changes."],
            ],
        ),
        (
            "09_procurement_standard.pdf",
            "Northwind Labs - Vendor Procurement Standard",
            [
                ["Security Review", "Every SaaS vendor handling company files must provide SOC 2 Type II attestation.", "Data Processing Addendums are signed by Legal before onboarding."],
                ["Renewal Notice", "Cancel auto-renewing contracts at least 30 days before term expiration."],
            ],
        ),
    ]
    for fname, title, pages in pdf_specs:
        write_pdf(CORPUS_DIR / fname, title, pages)

    # 10-13: 4 DOCX files
    docx_specs: list[tuple[str, str, list[tuple[str, list[str]]]]] = [
        (
            "10_q3_vendor_review.docx",
            "Q3 Vendor Review - Northwind Labs",
            [
                ("Summary", ["Teams reviewed: Platform Engineering, Operations, and Design Systems.", "The Q3 vendor budget of USD 48,000 was approved by the Finance Committee chaired by Priya Nair on April 1, 2025."]),
                ("Decision Table", ["CloudScale Hosting | Approved | USD 24,000 | SOC 2 verified", "DocuFlow Systems | Approved | USD 14,000 | OCR & workflow", "Metro Logistics | Approved | USD 10,000 | Hardware shipping", "Vertex Data Sync | Rejected | USD 0 | Missing SOC 2 Type II and 30-day retention gap"]),
            ],
        ),
        (
            "11_team_offsite_notes.docx",
            "Spring Team Offsite Notes - Northwind Labs",
            [
                ("Q2 Priorities", ["Reduce onboarding knowledge lookup time from 45 minutes to under 2 minutes.", "Consolidate policy PDFs, Docs, and spreadsheets into one permission-aware Company Brain index."]),
                ("Action Items", ["Owner: Platform Team - Ship Docling OCR ingestion by May 2025.", "Owner: Security Team - Verify owner-level ACL isolation across Qdrant and PostgreSQL."]),
            ],
        ),
        (
            "12_engineering_hiring_rubric.docx",
            "Engineering Hiring Rubric 2025",
            [
                ("Evaluation Pillars", ["System Design: clarity on failure modes and data flow.", "Code Quality: small single-purpose functions and clean tests."]),
                ("Panel Guidelines", ["Submit structured written feedback within 24 hours of interview completion."]),
            ],
        ),
        (
            "13_customer_support_sla.docx",
            "Enterprise Support SLA Guide",
            [
                ("Response Targets", ["Priority P1: 30 minutes initial response.", "Priority P2: 4 business hours initial response."]),
                ("Escalation", ["Tag #support-escalations with customer tenant ID and trace ID."]),
            ],
        ),
    ]
    for fname, title, sections in docx_specs:
        write_docx(CORPUS_DIR / fname, title, sections)

    # 14-15: 1 CSV + 1 XLSX
    write_csv(
        CORPUS_DIR / "14_department_budgets_2025.csv",
        [
            ["Department", "Quarter", "Allocated_USD", "Owner", "Status"],
            ["Platform Engineering", "Q3 2025", "24000", "Tariq Hasan", "Approved"],
            ["Operations", "Q3 2025", "14000", "Nadia Karim", "Approved"],
            ["Design Systems", "Q3 2025", "10000", "Priya Nair", "Approved"],
            ["Security Audit", "Q3 2025", "12500", "Samira Patel", "Planned"],
        ],
    )
    write_xlsx(
        CORPUS_DIR / "15_finance_approval_matrix.xlsx",
        "ApprovalMatrix",
        [
            ["Tier", "Amount_Range", "Required_Approvers", "Notes"],
            ["Tier 1", "Up to USD 1,200", "Direct Manager", "Standard international travel limit"],
            ["Tier 2", "USD 1,201 to USD 15,000", "Manager + Finance Operations", "Dual sign-off required before booking"],
            ["Tier 3", "Above USD 15,000", "VP Finance + Executive Sponsor", "Board summary for contracts > 50k"],
            ["Approved Vendors", "Up to USD 15,000", "Department Head", "CloudScale Hosting, DocuFlow Systems, Metro Logistics"],
        ],
    )

    # 16-17: 2 PPTX decks
    write_pptx(
        CORPUS_DIR / "16_platform_roadmap_deck.pptx",
        [
            ("Northwind Labs - Platform Roadmap 2025", ["One index across Drive, local fixtures, and manual uploads", "Owner: Platform Engineering"]),
            ("Q3 Hybrid Retrieval & MCP Architecture", ["Docling OCR ingestion for scanned PDFs", "Qdrant + PostgreSQL RRF hybrid search", "MCP tool calling for live workspace queries"]),
        ],
    )
    write_pptx(
        CORPUS_DIR / "17_security_training_deck.pptx",
        [
            ("Annual Security Awareness Training", ["Phishing reporting via #sec-ops", "Hardware 2FA mandatory for all accounts"]),
            ("Lost Laptop Protocol", ["Report within 1 hour to IT Support and Security", "Remote wipe + OAuth/VPN token revocation"]),
        ],
    )

    # 18-19: 2 Scanned image-only PDFs for Docling OCR
    write_scanned_pdf(
        CORPUS_DIR / "18_scanned_invoice_batch.pdf",
        [
            [
                "NORTHWIND LABS - SCANNED VENDOR INVOICE",
                "Invoice Number: INV-2025-0419",
                "Vendor: CloudScale Hosting Ltd.",
                "Billing Period: April 2025 Compute Clusters",
                "Total Amount Due: USD 3,420.00",
                "Payment Terms: Net 30 Days",
                "Approved By: Priya Nair (Finance Committee)",
            ],
            [
                "SCANNED RECEIPT SUMMARY - BATCH B",
                "Invoice Number: INV-2025-0420",
                "Vendor: DocuFlow Systems",
                "Total Amount Due: USD 1,150.00",
                "Payment Terms: Net 15 Days",
            ],
        ],
    )
    write_scanned_pdf(
        CORPUS_DIR / "19_scanned_facility_badge_log.pdf",
        [
            [
                "NORTHWIND LABS - FACILITY ACCESS RECEIPT",
                "Badge Batch: NB-2025-05",
                "Issued To: New Hire Cohort May 2025",
                "Security Desk Contact: ext 4410",
                "Replacement Fee for Lost Keycard: USD 25.00",
            ]
        ],
    )

    # 20: 1 Second-language PDF (Spanish summary)
    write_pdf(
        CORPUS_DIR / "20_politica_viajes_resumen_es.pdf",
        "Northwind Labs - Resumen de Politica de Viajes (ES)",
        [
            [
                "Limite de Reembolso Internacional",
                "El limite de reembolso para viajes internacionales es de USD 1,200 por viaje.",
                "Los gastos superiores requieren aprobacion previa del gerente y del equipo de finanzas.",
                "Los recibos detallados deben enviarse dentro de los 14 dias posteriores al regreso.",
            ]
        ],
    )

    print(f"Generated {len(list(CORPUS_DIR.iterdir()))} corpus documents in {CORPUS_DIR}")


if __name__ == "__main__":
    main()
