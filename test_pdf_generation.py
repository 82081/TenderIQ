from pathlib import Path

from backend.services.report_service import generate_tender_analysis_report
from backend.services.pdf_report_service import generate_pdf_report

boq_file = Path("sample_data/BOQ_Schedule-B(1).xlsx")
corrigendum_file = Path("sample_data/Corrigendum_01_dt_01.12.2026.pdf")
original_tender_file = Path("uploads/07c8536972744f5dbf1b4ac47c680d79.pdf")

report = generate_tender_analysis_report(
    boq_file,
    corrigendum_file,
    original_tender_file,
)

pdf_stream = generate_pdf_report(report)

Path("output").mkdir(exist_ok=True)

output_file = Path("output/tenderiq_analysis_report_test.pdf")
output_file.write_bytes(pdf_stream.getvalue())

print("PDF generated successfully!")
print("File:", output_file)
print("Size:", output_file.stat().st_size, "bytes")
print("PDF header:", output_file.read_bytes()[:8])
