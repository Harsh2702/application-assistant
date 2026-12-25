"""Builds the emailed spreadsheet, because n8n's own Excel step cannot make links."""
import io

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE


def make_xlsx(rows: list[dict]) -> bytes:
    book = Workbook()
    sheet = book.active
    columns = list(rows[0]) if rows else []
    sheet.append(columns)
    for row in rows:
        sheet.append([ILLEGAL_CHARACTERS_RE.sub("", v) if isinstance(v, str) else v
                      for v in (row.get(c) for c in columns)])
        for cell in sheet[sheet.max_row]:
            if not isinstance(cell.value, str):
                continue
            cell.data_type = "s"   # scraped text must never run as a formula
            if cell.value.startswith(("https://", "http://")) and " " not in cell.value:
                cell.hyperlink, cell.style = cell.value, "Hyperlink"
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()
