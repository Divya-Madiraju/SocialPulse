"""Real multi-format exporters generating valid PDF, XLSX, CSV, and JSON report files."""

import csv
import json
from io import BytesIO, StringIO
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def export_json_bytes(report: dict[str, Any]) -> bytes:
    return json.dumps(report, indent=2, default=str).encode("utf-8")


def export_csv_bytes(report: dict[str, Any]) -> bytes:
    buf = StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Section", "Metric / Term", "Value", "Details"])
    writer.writerow(["Metadata", "Title", report.get("title", ""), report.get("generated_at", "")])
    writer.writerow(["Metadata", "Report Type", report.get("report_type", ""), report.get("data_notice", "")])
    for key, val in (report.get("summary_metrics") or {}).items():
        writer.writerow(["Summary", key, val, ""])
    for row in report.get("rows") or []:
        writer.writerow([
            row.get("section", "Data"),
            row.get("label", ""),
            row.get("value", ""),
            row.get("detail", ""),
        ])
    return buf.getvalue().encode("utf-8")


def export_xlsx_bytes(report: dict[str, Any]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Executive Summary"

    header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    ws.append(["SocialPulse Analytics Report"])
    ws["A1"].font = Font(size=15, bold=True)
    ws.append(["Title", report.get("title", "")])
    ws.append(["Type", report.get("report_type", "")])
    ws.append(["Generated At", report.get("generated_at", "")])
    ws.append(["Data Notice", report.get("data_notice", "")])
    ws.append([])

    ws.append(["Metric", "Value"])
    for cell in ws[ws.max_row]:
        cell.fill = header_fill
        cell.font = header_font
    for k, v in (report.get("summary_metrics") or {}).items():
        ws.append([str(k).replace("_", " ").title(), v])

    ws.column_dimensions["A"].width = 34
    ws.column_dimensions["B"].width = 48

    rows_data = report.get("rows") or []
    if rows_data:
        ws2 = wb.create_sheet("Detailed Data")
        ws2.append(["Section", "Label", "Value", "Detail"])
        for cell in ws2[1]:
            cell.fill = header_fill
            cell.font = header_font
        for row in rows_data:
            ws2.append([row.get("section", ""), row.get("label", ""), row.get("value", ""), row.get("detail", "")])
        ws2.column_dimensions["A"].width = 20
        ws2.column_dimensions["B"].width = 34
        ws2.column_dimensions["C"].width = 18
        ws2.column_dimensions["D"].width = 48

    out = BytesIO()
    wb.save(out)
    return out.getvalue()


def export_pdf_bytes(report: dict[str, Any]) -> bytes:
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, title=str(report.get("title", "SocialPulse Report")))
    styles = getSampleStyleSheet()
    story = [
        Paragraph("SocialPulse Intelligence Report", styles["Title"]),
        Spacer(1, 6),
        Paragraph(f"<b>{report.get('title', '')}</b>", styles["Heading2"]),
        Paragraph(
            f"Type: {report.get('report_type', '')} | Generated: {report.get('generated_at', '')}",
            styles["Normal"],
        ),
        Paragraph(
            f"<i>{report.get('data_notice', '')}</i>",
            styles["Normal"],
        ),
        Spacer(1, 14),
        Paragraph("Summary Metrics", styles["Heading3"]),
    ]

    metric_rows = [["Metric", "Value"]]
    for k, v in (report.get("summary_metrics") or {}).items():
        metric_rows.append([str(k).replace("_", " ").title(), str(v)])

    table = Table(metric_rows, colWidths=[260, 220])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(table)

    detail_rows = report.get("rows") or []
    if detail_rows:
        story.extend([Spacer(1, 16), Paragraph("Detailed Breakdown", styles["Heading3"])])
        data = [["Section", "Item", "Value", "Detail"]]
        for r in detail_rows[:40]:
            data.append([str(r.get("section", "")), str(r.get("label", ""))[:36], str(r.get("value", "")), str(r.get("detail", ""))[:48]])
        dtable = Table(data, colWidths=[80, 140, 80, 180])
        dtable.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                    ("PADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(dtable)

    doc.build(story)
    return buf.getvalue()
