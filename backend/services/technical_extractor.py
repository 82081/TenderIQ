
import re

from backend.services.boq_parser import parse_boq


NUMBER = r"\d+(?:\.\d+)?"


CAPACITY_PATTERN = re.compile(
    rf"(?P<start>{NUMBER})"
    rf"(?:\s*[-–to]+\s*(?P<end>{NUMBER}))?"
    rf"\s*(?P<unit>Nm3/hr|m3/hr|m³/hr|LPS|LPH|LPM)\b",
    re.IGNORECASE,
)


HEAD_PATTERN = re.compile(
    rf"(?:at|against|x)\s*(?P<value>{NUMBER})"
    rf"\s*(?P<unit>MWC|m(?:\s+total)?(?:\s+head)?)\b",
    re.IGNORECASE,
)


POWER_PATTERN = re.compile(
    rf"(?P<value>{NUMBER})\s*kW\b",
    re.IGNORECASE,
)


VOLTAGE_PATTERN = re.compile(
    rf"(?P<value>{NUMBER})\s*(?P<unit>kV|V)\b",
    re.IGNORECASE,
)


PRESSURE_PATTERN = re.compile(
    rf"(?P<value>{NUMBER})\s*kg\s*/\s*cm2",
    re.IGNORECASE,
)


def extract_technical_attributes(description: str) -> dict:
    """
    Extract common technical values from a BOQ description.

    These are pattern-based candidates, not verified
    engineering interpretations.
    """

    capacity_matches = []

    for match in CAPACITY_PATTERN.finditer(description):
        capacity_matches.append({
            "start_value": float(match.group("start")),
            "end_value": (
                float(match.group("end"))
                if match.group("end")
                else None
            ),
            "unit": match.group("unit"),
            "source_text": match.group(0),
        })

    def extract_matches(pattern, unit_group=None):
        results = []

        for match in pattern.finditer(description):
            result = {
                "value": float(match.group("value")),
                "source_text": match.group(0),
            }

            if unit_group:
                result["unit"] = match.group(unit_group)

            results.append(result)

        return results

    return {
        "capacity": capacity_matches,
        "head": extract_matches(
            HEAD_PATTERN,
            "unit"
        ),
        "motor_power": extract_matches(
            POWER_PATTERN
        ),
        "voltage": extract_matches(
            VOLTAGE_PATTERN,
            "unit"
        ),
        "pressure": extract_matches(
            PRESSURE_PATTERN
        ),
    }


def extract_boq_technical_data(file_path: str) -> dict:
    """
    Extract BOQ items and identify technical attributes
    from each item's original description.
    """

    boq_data = parse_boq(file_path)

    extracted_items = []

    for item in boq_data["items"]:

        attributes = extract_technical_attributes(
            item["description"]
        )

        extracted_items.append({
            "item_no": item["item_no"],
            "section": item["section"],
            "description": item["description"],
            "quantity": item["quantity"],
            "unit": item["unit"],
            "reference": item["reference"],
            "technical_attributes": attributes,
            "source": item["source"],
        })

    return {
        "filename": boq_data["filename"],
        "total_items": len(extracted_items),
        "items": extracted_items,
        "status": "success",
    }
