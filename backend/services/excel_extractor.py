
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter


def extract_excel_data(file_path: str) -> dict:
    """
    Extract structured data from Excel workbooks.

    Preserves:
    - Workbook filename
    - Sheet names
    - Row and column positions
    - Cell addresses
    - Cell values
    - Cell data types
    """

    excel_path = Path(file_path)

    if not excel_path.exists():
        raise FileNotFoundError(
            f"Excel file not found: {file_path}"
        )

    if excel_path.suffix.lower() not in {".xlsx", ".xlsm"}:
        raise ValueError(
            "Only .xlsx and .xlsm files are supported currently."
        )

    workbook = None

    try:
        workbook = load_workbook(
            filename=excel_path,
            data_only=False,
            read_only=True
        )

        extracted_sheets = []

        for worksheet in workbook.worksheets:

            extracted_rows = []

            for row_number, row in enumerate(
                worksheet.iter_rows(),
                start=1
            ):

                cells = []

                for column_number, cell in enumerate(
                    row,
                    start=1
                ):

                    if cell.value is not None:

                        column_letter = get_column_letter(
                            column_number
                        )

                        cell_address = (
                            f"{column_letter}{row_number}"
                        )

                        cells.append({
                            "cell": cell_address,
                            "row": row_number,
                            "column": column_number,
                            "value": cell.value,
                            "data_type": cell.data_type,
                        })

                if cells:
                    extracted_rows.append({
                        "row_number": row_number,
                        "cells": cells,
                    })

            extracted_sheets.append({
                "sheet_name": worksheet.title,
                "total_rows": worksheet.max_row,
                "total_columns": worksheet.max_column,
                "extracted_rows": extracted_rows,
            })

        return {
            "filename": excel_path.name,
            "total_sheets": len(extracted_sheets),
            "sheets": extracted_sheets,
            "status": "success",
        }

    except Exception as error:
        raise RuntimeError(
            f"Excel extraction failed: {error}"
        ) from error

    finally:
        if workbook is not None:
            workbook.close()
