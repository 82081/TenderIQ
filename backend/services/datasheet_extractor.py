
import re
from pathlib import Path

from backend.services.pdf_extractor import extract_pdf_text


def normalize_text(text: str) -> str:
    """Normalize whitespace while preserving readable evidence."""
    return re.sub(r"\s+", " ", text).strip()


def extract_field(text: str, label: str, value_pattern: str):
    """
    Extract a value associated with a Data Sheet parameter.
    Returns the value and matching source evidence.
    """

    pattern = (
        re.escape(label)
        + r"\s*(?P<value>"
        + value_pattern
        + r")"
    )

    match = re.search(
        pattern,
        text,
        re.IGNORECASE
    )

    if not match:
        return None

    return {
        "value": match.group("value").strip(),
        "evidence": match.group(0).strip(),
    }


def parse_datasheet_page(
    page_text: str,
    filename: str,
    page_number: int,
    sheet_code: str,
) -> dict:

    text = normalize_text(page_text)

    if sheet_code == "DS-02":
        fields = {
            "discharge_per_pump": extract_field(
                text, "Discharge (per pump)",
                r"[\d.]+\s*LPS"
            ),
            "rated_head": extract_field(
                text, "Total dynamic head (TDH)",
                r"[\d.]+\s*m"
            ),
            "operating_head_range": extract_field(
                text, "TDH range (operating)",
                r"[\d.]+\s*m\s*to\s*[\d.]+\s*m"
            ),
            "speed": extract_field(
                text, "Speed",
                r"[\d.]+\s*rpm"
            ),
            "npsh_available": extract_field(
                text, "NPSH available",
                r"[\d.]+\s*m(?:\s*\(at sump LWL\))?"
            ),
            "minimum_efficiency": extract_field(
                text, "Minimum pump efficiency at rated duty",
                r"[\d.]+\s*%"
            ),
            "shutoff_head": extract_field(
                text, "Shut-off head",
                r"[\d.]+\s*%\s*to\s*[\d.]+\s*%"
            ),
            "motor_rating": extract_field(
                text, "Rating",
                r"[\d.]+\s*kW"
            ),
            "motor_voltage": extract_field(
                text, "Voltage",
                r"[\d.]+\s*kV"
            ),
        }

    elif sheet_code == "DS-04":
        fields = {
            "dosing_capacity": extract_field(
                text, "Dosing capacity (each)",
                r"[\d.]+\s*-\s*[\d.]+\s*LPH\s*\(adjustable\)"
            ),
            "design_discharge_pressure": extract_field(
                text, "Design discharge pressure",
                r"[\d.]+\s*kg/cm2\s*\(g\)"
            ),
            "turndown": extract_field(
                text, "Turndown",
                r"[\d.]+:\d+\s*by manual stroke length adjustment"
            ),
            "motor_rating": extract_field(
                text, "Rating",
                r"[\d.]+\s*kW"
            ),
            "motor_voltage": extract_field(
                text, "Voltage",
                r"[\d.]+\s*V"
            ),
        }

    else:
        raise ValueError(
            f"Unsupported Data Sheet: {sheet_code}"
        )

    extracted_fields = {}

    for field_name, result in fields.items():
        if result is not None:
            extracted_fields[field_name] = result

    return {
        "sheet_code": sheet_code,
        "filename": filename,
        "source_page": page_number,
        "fields": extracted_fields,
        "status": (
            "success"
            if extracted_fields
            else "no_fields_detected"
        ),
    }


def extract_datasheets(file_path: str) -> dict:
    """
    Extract DS-02 and DS-04 from the original tender PDF.
    Retains source page numbers and matching text evidence.
    """

    pdf_path = Path(file_path)

    if not pdf_path.exists():
        raise FileNotFoundError(
            f"Tender PDF not found: {file_path}"
        )

    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError(
            "Only PDF files are supported."
        )

    pdf_data = extract_pdf_text(str(pdf_path))

    page_mapping = {
        "DS-02": 18,
        "DS-04": 20,
    }

    datasheets = []

    for sheet_code, page_number in page_mapping.items():

        page_text = pdf_data["pages"][page_number - 1]["text"]

        if sheet_code not in page_text:
            raise ValueError(
                f"{sheet_code} was not found on page {page_number}."
            )

        result = parse_datasheet_page(
            page_text=page_text,
            filename=pdf_data["filename"],
            page_number=page_number,
            sheet_code=sheet_code,
        )

        datasheets.append(result)

    return {
        "filename": pdf_data["filename"],
        "total_datasheets": len(datasheets),
        "datasheets": datasheets,
        "status": "success",
    }
