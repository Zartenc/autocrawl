import uuid
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font


# 导出文件存放目录
EXPORT_DIR = Path(__file__).resolve().parent.parent / "exports"
EXPORT_DIR.mkdir(exist_ok=True)


def export_to_excel(data: list[dict], fields: list[str]) -> str:
    """将采集数据导出为 Excel 文件，返回文件名"""

    wb = Workbook()
    ws = wb.active
    ws.title = "采集结果"

    # 写入表头
    header_font = Font(bold=True)
    for col_idx, field_name in enumerate(fields, start=1):
        cell = ws.cell(row=1, column=col_idx, value=field_name)
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")

    # 写入数据
    for row_idx, item in enumerate(data, start=2):
        for col_idx, field_name in enumerate(fields, start=1):
            ws.cell(row=row_idx, column=col_idx, value=item.get(field_name, ""))

    # 自动调整列宽
    for col_idx, field_name in enumerate(fields, start=1):
        max_len = len(field_name)
        for row_idx in range(2, len(data) + 2):
            val = str(ws.cell(row=row_idx, column=col_idx).value or "")
            max_len = max(max_len, len(val))
        ws.column_dimensions[chr(64 + col_idx) if col_idx <= 26 else "A"].width = min(
            max_len + 4, 60
        )

    filename = f"crawl_{uuid.uuid4().hex[:8]}.xlsx"
    filepath = EXPORT_DIR / filename
    wb.save(str(filepath))
    return filename
