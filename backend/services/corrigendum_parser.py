
import re
from pathlib import Path

from backend.services.pdf_extractor import extract_pdf_text


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def parse_corrigendum(file_path: str) -> dict:
    """Extract structured amendments from a corrigendum PDF."""

    pdf_path = Path(file_path)

    if not pdf_path.exists():
        raise FileNotFoundError(
            f"Corrigendum PDF not found: {file_path}"
        )

    pdf_data = extract_pdf_text(str(pdf_path))
    amendments = []

    for page in pdf_data["pages"]:
        text = normalize_text(page["text"])

        def add(reference, parameter, original, revised, evidence):
            amendments.append({
                "reference": reference,
                "parameter": parameter,
                "original_value": original,
                "revised_value": revised,
                "source": {
                    "filename": pdf_data["filename"],
                    "page": page["page_number"],
                },
                "evidence": evidence,
            })

        # DS-02: Clear water pump
        pattern = (
            r"DS-02\s*\(Clear Water Pumps CWP-201 to 203\)"
            r".*?Rated head:\s*(?P<old>[\d.]+\s*m)"
            r";\s*Operating head range:\s*"
            r"(?P<old_range>[\d.]+\s*m\s*to\s*[\d.]+\s*m)"
            r".*?Rated head:\s*(?P<new>[\d.]+\s*m)"
            r";\s*Operating head range:\s*"
            r"(?P<new_range>[\d.]+\s*m\s*to\s*[\d.]+\s*m)"
        )

        match = re.search(pattern, text, re.IGNORECASE)

        if match:
            evidence = match.group(0)
            add("Section VII - DS-02", "Rated head",
                match.group("old"), match.group("new"), evidence)
            add("Section VII - DS-02", "Operating head range",
                match.group("old_range"), match.group("new_range"), evidence)

        # DS-04: PAC dosing capacity
        pattern = (
            r"DS-04\s*\(PAC Dosing Pumps DP-401 to 403\)"
            r".*?Capacity:\s*(?P<old>[\d\s-]+LPH)"
            r"\s*\(adjustable\)"
            r".*?Capacity:\s*(?P<new>[\d\s-]+LPH)"
            r"\s*\(adjustable\)"
        )

        match = re.search(pattern, text, re.IGNORECASE)

        if match:
            add("Section VII - DS-04", "Dosing capacity",
                match.group("old").strip(),
                match.group("new").strip(), match.group(0))

        # MBR Full Supply Level
        pattern = (
            r"Full Supply Level revised from "
            r"(?P<old>RL\s*[\d.]+)"
            r"\s*to\s*(?P<new>RL\s*[\d.]+)"
        )

        match = re.search(pattern, text, re.IGNORECASE)

        if match:
            add("Drawing DMC/WTP/HYD/05", "MBR Full Supply Level",
                match.group("old"), match.group("new"), match.group(0))

        # Bid submission deadline
        pattern = (
            r"Last date of bid submission:\s*"
            r"(?P<old>\d{2}-\d{2}-\d{4},\s*[\d:]+\s*hrs)"
            r".*?Last date of bid submission:\s*"
            r"(?P<new>\d{2}-\d{2}-\d{4},\s*[\d:]+\s*hrs)"
        )

        match = re.search(pattern, text, re.IGNORECASE)

        if match:
            add("Section I - Clause 1.4", "Bid submission deadline",
                match.group("old"), match.group("new"), match.group(0))

        # Technical bid opening
        pattern = (
            r"Technical bid opening:\s*"
            r"(?P<old>\d{2}-\d{2}-\d{4},\s*[\d:]+\s*hrs)"
            r".*?Technical bid opening:\s*"
            r"(?P<new>\d{2}-\d{2}-\d{4},\s*[\d:]+\s*hrs)"
        )

        match = re.search(pattern, text, re.IGNORECASE)

        if match:
            add("Section I - Clause 1.4", "Technical bid opening",
                match.group("old"), match.group("new"), match.group(0))

        # BOQ interpretation instruction
        instruction = (
            "BOQ item descriptions shall be read in conjunction "
            "with this corrigendum. BOQ file is not being re-issued."
        )

        if instruction.lower() in text.lower():
            add("Section VIII - BOQ", "BOQ interpretation instruction",
                "Original BOQ descriptions",
                "Read in conjunction with this corrigendum",
                instruction)

    return {
        "filename": pdf_data["filename"],
        "total_pages": pdf_data["total_pages"],
        "total_amendments": len(amendments),
        "amendments": amendments,
        "status": "success" if amendments else "no_amendments_detected",
    }
