"""
parser.py — Parse uploaded Excel (.xlsx / .xls) and Word (.docx) files
Returns a unified dict used by prompt_builder.py
"""
import io
import csv
from typing import Any


def parse_file(file_bytes: bytes, ext: str, filename: str) -> dict:
    """
    Parse raw file bytes and return a unified structure:
    {
        "file_type": "excel" | "word",
        "filename":  str,
        "headers":   list[str],          # Excel only
        "rows":      list[list[Any]],    # Excel only
        "row_count": int,
        "raw_csv":   str,                # Excel: CSV string; Word: plain text
    }
    """
    if ext in ("xlsx", "xls"):
        return _parse_excel(file_bytes, filename, ext)
    else:
        return _parse_word(file_bytes, filename)


# ── Excel parsing ──────────────────────────────────────────────────────────────

def _parse_excel(file_bytes: bytes, filename: str, ext: str) -> dict:
    import openpyxl

    wb = openpyxl.load_workbook(io.BytesIO(file_bytes), read_only=True, data_only=True)
    ws = wb.active

    all_rows: list[list[Any]] = []
    for row in ws.iter_rows(values_only=True):
        all_rows.append([cell if cell is not None else "" for cell in row])

    wb.close()

    if not all_rows:
        return {
            "file_type": "excel",
            "filename": filename,
            "headers": [],
            "rows": [],
            "row_count": 0,
            "raw_csv": "",
        }

    headers = [str(h).strip() for h in all_rows[0]]
    data_rows = [
        row for row in all_rows[1:]
        if any(str(cell).strip() for cell in row)
    ]

    # Build CSV string
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers)
    writer.writerows(data_rows)
    raw_csv = buf.getvalue()

    return {
        "file_type": "excel",
        "filename": filename,
        "headers": headers,
        "rows": data_rows,
        "row_count": len(data_rows),
        "raw_csv": raw_csv,
    }


# ── Word parsing ───────────────────────────────────────────────────────────────

def _parse_word(file_bytes: bytes, filename: str) -> dict:
    from docx import Document

    doc = Document(io.BytesIO(file_bytes))
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]

    # Also extract text from tables
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                text = cell.text.strip()
                if text and text not in paragraphs:
                    paragraphs.append(text)

    raw_text = "\n".join(paragraphs)

    return {
        "file_type": "word",
        "filename": filename,
        "headers": [],
        "rows": [],
        "row_count": len(paragraphs),
        "raw_csv": raw_text,
    }
