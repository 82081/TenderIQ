import re
from pathlib import Path

from backend.services.boq_parser import parse_boq
from backend.services.corrigendum_parser import parse_corrigendum
from backend.services.datasheet_extractor import extract_datasheets


PARAMETER_MAPPING = {
    ("DS-02", "Rated head"): "rated_head",
    ("DS-02", "Operating head range"): "operating_head_range",
    ("DS-04", "Dosing capacity"): "dosing_capacity",
}


def normalize_value(value) -> str:
    """Normalize formatting without changing the underlying measurement."""

    if value is None:
        return ""

    text = str(value).strip().lower()
    text = text.replace("\u00a0", " ")
    text = re.sub(r"[‐‑‒–—−]", "-", text)
    text = re.sub(r"\(adjustable\)", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s+", "", text)
    return text.rstrip(".")


def get_datasheet_code(reference):
    """Extract a supported Data Sheet code from a reference."""

    text = str(reference or "").upper()

    for code in ("DS-02", "DS-04"):
        pattern = code.replace("-", r"\s*-\s*")
        if re.search(pattern, text):
            return code

    return None


def get_boq_item_for_reference(boq_items, reference):
    """
    Match BOQ items using the Data Sheet code in their actual
    reference column. No item-number mapping is hardcoded.
    """

    sheet_code = get_datasheet_code(reference)

    if not sheet_code:
        return []

    matched_items = []

    for item in boq_items:
        item_reference = item.get("reference")

        if get_datasheet_code(item_reference) == sheet_code:
            matched_items.append(item)

    return matched_items


def classify_change(original_value, revised_value):
    """Classify the amendment based on its extracted values."""

    original = normalize_value(original_value)
    revised = normalize_value(revised_value)

    if not original and revised:
        return "added"

    if original and not revised:
        return "removed"

    if original == revised:
        return "unchanged"

    return "modified"


def verify_against_datasheet(amendment, datasheet_lookup):
    """
    Check whether the amendment's original value matches
    the corresponding value in the original tender Data Sheet.
    """

    sheet_code = get_datasheet_code(amendment.get("reference"))
    parameter = amendment.get("parameter")
    field_name = PARAMETER_MAPPING.get((sheet_code, parameter))

    if not sheet_code:
        return {
            "status": "needs_review",
            "original_datasheet_value": None,
            "datasheet_source": None,
            "review_reason": "No supported Data Sheet reference was detected.",
        }

    if not field_name:
        return {
            "status": "needs_review",
            "original_datasheet_value": None,
            "datasheet_source": None,
            "review_reason": (
                f"No parameter mapping exists for {parameter} "
                f"in {sheet_code}."
            ),
        }

    datasheet = datasheet_lookup.get(sheet_code)

    if not datasheet:
        return {
            "status": "needs_review",
            "original_datasheet_value": None,
            "datasheet_source": None,
            "review_reason": (
                f"The original tender does not contain extracted "
                f"data for {sheet_code}."
            ),
        }

    field = datasheet.get("fields", {}).get(field_name)

    if not field:
        return {
            "status": "needs_review",
            "original_datasheet_value": None,
            "datasheet_source": None,
            "review_reason": (
                f"The field {field_name} was not extracted "
                f"from {sheet_code}."
            ),
        }

    original_value = amendment.get("original_value")
    datasheet_value = field.get("value")

    if not normalize_value(original_value) or not normalize_value(datasheet_value):
        verification_status = "needs_review"
        review_reason = "The original value or Data Sheet value is empty."
    elif normalize_value(original_value) == normalize_value(datasheet_value):
        verification_status = "verified_match"
        review_reason = None
    else:
        verification_status = "needs_review"
        review_reason = (
            "The amendment's original value does not match "
            "the extracted original Data Sheet value."
        )

    return {
        "status": verification_status,
        "original_datasheet_value": datasheet_value,
        "datasheet_source": {
            "filename": datasheet["filename"],
            "sheet": sheet_code,
            "page": datasheet["source_page"],
            "field": field_name,
            "evidence": field["evidence"],
        },
        "review_reason": review_reason,
    }


def compare_tender_documents(
    boq_file: str,
    corrigendum_file: str,
    original_tender_file: str,
) -> dict:
    """
    Compare BOQ references, original Data Sheets and corrigendum
    amendments while preserving source evidence and report compatibility.
    """

    boq_path = Path(boq_file)
    corrigendum_path = Path(corrigendum_file)
    tender_path = Path(original_tender_file)

    for path, label in (
        (boq_path, "BOQ"),
        (corrigendum_path, "Corrigendum"),
        (tender_path, "Original tender"),
    ):
        if not path.exists():
            raise FileNotFoundError(
                f"{label} file not found: {path}"
            )

    boq_data = parse_boq(str(boq_path))
    corrigendum_data = parse_corrigendum(str(corrigendum_path))
    datasheet_data = extract_datasheets(str(tender_path))

    datasheet_lookup = {
        sheet["sheet_code"]: sheet
        for sheet in datasheet_data["datasheets"]
    }

    comparisons = []

    for amendment in corrigendum_data["amendments"]:
        reference = amendment.get("reference", "")
        sheet_code = get_datasheet_code(reference)

        affected_items = get_boq_item_for_reference(
            boq_data["items"],
            reference,
        )

        verification = verify_against_datasheet(
            amendment,
            datasheet_lookup,
        )

        review_reasons = []

        if verification["review_reason"]:
            review_reasons.append(verification["review_reason"])

        if not sheet_code:
            boq_match_status = "not_applicable"
            matching_method = "no_supported_datasheet_reference"
            matching_confidence = "none"
        elif affected_items:
            boq_match_status = "matched"
            matching_method = "exact_datasheet_code_in_boq_reference"
            matching_confidence = "high"
        else:
            boq_match_status = "not_found"
            matching_method = "exact_datasheet_code_in_boq_reference"
            matching_confidence = "none"
            review_reasons.append(
                f"No BOQ item reference matched {sheet_code}. "
                "Check the BOQ reference column manually."
            )

        change_type = classify_change(
            amendment.get("original_value"),
            amendment.get("revised_value"),
        )

        comparisons.append({
            # Existing fields retained for API and frontend compatibility.
            "reference": reference,
            "parameter": amendment.get("parameter"),
            "original_value": amendment.get("original_value"),
            "revised_value": amendment.get("revised_value"),
            "original_datasheet_value": (
                verification["original_datasheet_value"]
            ),
            "affected_boq_items": [
                {
                    "item_no": item["item_no"],
                    "description": item["description"],
                    "source": item["source"],
                }
                for item in affected_items
            ],
            "verification_status": verification["status"],
            "datasheet_source": verification["datasheet_source"],
            "amendment_status": "amended",
            "amendment_source": amendment.get("source"),
            "evidence": amendment.get("evidence"),

            # New comparison intelligence.
            "change_type": change_type,
            "boq_match_status": boq_match_status,
            "matching_method": matching_method,
            "matching_confidence": matching_confidence,
            "review_reason": review_reasons,
            "original_value_matches_datasheet": (
                verification["status"] == "verified_match"
            ),
        })

    verified_count = sum(
        item["verification_status"] == "verified_match"
        for item in comparisons
    )

    review_count = sum(
        item["verification_status"] == "needs_review"
        for item in comparisons
    )

    change_summary = {
        change_type: sum(
            item["change_type"] == change_type
            for item in comparisons
        )
        for change_type in ("added", "removed", "modified", "unchanged")
    }

    return {
        "boq_filename": boq_data["filename"],
        "corrigendum_filename": corrigendum_data["filename"],
        "original_tender_filename": datasheet_data["filename"],
        "total_boq_items": boq_data["total_items"],
        "total_amendments": len(comparisons),
        "verified_matches": verified_count,
        "needs_review": review_count,
        "comparisons": comparisons,
        "change_summary": change_summary,
        "status": "success",
    }