
import re

from backend.services.excel_extractor import extract_excel_data


ITEM_PATTERN = re.compile(r"^[A-Z]\.\d+$")


def parse_boq(file_path: str) -> dict:
    """
    Extract structured BOQ items from the Schedule-B worksheet.

    Preserves:
    - Item number and section
    - Description, unit and quantity
    - Reference
    - Bidder-entered rate and amount, when available
    - Source cell locations for every extracted field
    """

    workbook_data = extract_excel_data(file_path)

    schedule = next(
        (
            sheet
            for sheet in workbook_data["sheets"]
            if sheet["sheet_name"].strip().lower() == "schedule-b"
        ),
        None,
    )

    if schedule is None:
        raise ValueError("Schedule-B worksheet was not found.")

    items = []
    current_section = None
    ignored_sheets = []

    for sheet in workbook_data["sheets"]:
        sheet_name = sheet["sheet_name"].strip().lower()

        if "superseded" in sheet_name or "draft" in sheet_name:
            ignored_sheets.append(sheet["sheet_name"])

    for row in schedule["extracted_rows"]:
        cells = {
            cell["column"]: cell
            for cell in row["cells"]
        }

        item_cell = cells.get(1)
        description_cell = cells.get(2)

        if not item_cell or not description_cell:
            continue

        item_number = str(item_cell["value"]).strip()
        description = str(description_cell["value"]).strip()

        # Identify section headings such as A, B, C, etc.
        if re.fullmatch(r"[A-Z]", item_number):
            current_section = {
                "code": item_number,
                "name": description,
            }
            continue

        # Accept only actual BOQ item numbers such as A.1 or B.2.
        if not ITEM_PATTERN.fullmatch(item_number):
            continue

        def get_cell(column_number):
            return cells.get(column_number)

        def get_value(column_number):
            cell = get_cell(column_number)
            return cell["value"] if cell else None

        unit_cell = get_cell(3)
        quantity_cell = get_cell(4)
        reference_cell = get_cell(5)
        rate_cell = get_cell(6)
        amount_cell = get_cell(7)

        items.append({
            "item_no": item_number,
            "section": current_section,
            "description": description,
            "unit": get_value(3),
            "quantity": get_value(4),
            "reference": get_value(5),
            "rate": get_value(6),
            "amount": get_value(7),
            "source": {
                "filename": workbook_data["filename"],
                "sheet": "Schedule-B",
                "row": row["row_number"],
                "item_cell": item_cell["cell"],
                "description_cell": description_cell["cell"],
                "unit_cell": unit_cell["cell"] if unit_cell else None,
                "quantity_cell": (
                    quantity_cell["cell"] if quantity_cell else None
                ),
                "reference_cell": (
                    reference_cell["cell"] if reference_cell else None
                ),
                "rate_cell": rate_cell["cell"] if rate_cell else None,
                "amount_cell": amount_cell["cell"] if amount_cell else None,
            },
        })

    return {
        "filename": workbook_data["filename"],
        "total_items": len(items),
        "items": items,
        "ignored_sheets": ignored_sheets,
        "status": "success",
    }
