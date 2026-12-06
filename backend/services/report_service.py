
from datetime import datetime, timezone
from pathlib import Path

from backend.services.boq_parser import parse_boq
from backend.services.datasheet_extractor import extract_datasheets
from backend.services.comparison_engine import compare_tender_documents


def generate_tender_analysis_report(
    boq_file: str,
    corrigendum_file: str,
    original_tender_file: str,
    original_filenames: dict | None = None,
) -> dict:
    """Generate a consolidated TenderIQ analysis report."""

    boq_data = parse_boq(boq_file)

    datasheet_data = extract_datasheets(original_tender_file)

    comparison_data = compare_tender_documents(
        boq_file=boq_file,
        corrigendum_file=corrigendum_file,
        original_tender_file=original_tender_file,
    )

    section_summary = {}

    for item in boq_data["items"]:
        section = item.get("section")
        section_code = section["code"] if section else "Uncategorized"

        section_summary[section_code] = (
            section_summary.get(section_code, 0) + 1
        )

    technical_requirements = []

    for datasheet in datasheet_data["datasheets"]:
        for field_name, field_data in datasheet["fields"].items():
            technical_requirements.append({
                "datasheet": datasheet["sheet_code"],
                "parameter": field_name,
                "value": field_data["value"],
                "source": {
                    "filename": datasheet["filename"],
                    "page": datasheet["source_page"],
                    "evidence": field_data["evidence"],
                },
            })

    verified_amendments = []
    review_required = []

    for amendment in comparison_data["comparisons"]:
        if amendment["verification_status"] == "verified_match":
            verified_amendments.append(amendment)
        else:
            review_required.append(amendment)

    # Preserve original uploaded filenames when supplied.
    # Fall back to parser filenames for direct service calls.
    original_filenames = original_filenames or {}

    document_names = {
        "boq": original_filenames.get(
            "boq",
            Path(boq_file).name,
        ),
        "corrigendum": original_filenames.get(
            "corrigendum",
            Path(corrigendum_file).name,
        ),
        "original_tender": original_filenames.get(
            "original_tender",
            Path(original_tender_file).name,
        ),
    }

    return {
        "report_title": "TenderIQ Tender Analysis Report",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": "success",
        "documents": document_names,
        "boq_summary": {
            "total_items": boq_data["total_items"],
            "sections": section_summary,
            "items": boq_data["items"],
            "ignored_sheets": boq_data["ignored_sheets"],
        },
        "technical_requirements": {
            "total_fields_extracted": len(technical_requirements),
            "requirements": technical_requirements,
        },
        "amendment_summary": {
            "total_amendments": comparison_data["total_amendments"],
            "verified_matches": comparison_data["verified_matches"],
            "needs_review": comparison_data["needs_review"],
            "verified_amendments": verified_amendments,
            "review_required": review_required,
        },
        "comparison_details": comparison_data["comparisons"],
        "review_notice": (
            "Amendments marked needs_review require further "
            "verification against their original source documents. "
            "Verified matches confirm original-value matching only; "
            "they do not certify revised technical suitability."
        ),
    }
