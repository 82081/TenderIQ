
import json
import os
import traceback
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import TenderAnalysis
from backend.services.report_service import (
    generate_tender_analysis_report,
)
from backend.services.pdf_report_service import generate_pdf_report


router = APIRouter(
    prefix="/api/v1/documents",
    tags=["Documents"],
)

UPLOAD_DIR = Path(os.getenv("TENDERIQ_UPLOAD_DIR", "uploads"))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".xlsx",
    ".xls",
    ".png",
    ".jpg",
    ".jpeg",
}

MAX_FILE_SIZE = 25 * 1024 * 1024


async def save_uploaded_file(file: UploadFile) -> Path:
    """Validate and save an uploaded file."""

    extension = Path(file.filename or "").suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {file.filename}",
        )

    content = await file.read()

    if not content:
        raise HTTPException(
            status_code=400,
            detail=f"Empty file: {file.filename}",
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds 25 MB: {file.filename}",
        )

    safe_filename = f"{uuid4().hex}{extension}"
    destination = UPLOAD_DIR / safe_filename

    destination.write_bytes(content)

    return destination


async def prepare_analysis_files(
    boq_file: UploadFile,
    corrigendum_file: UploadFile,
    original_tender_file: UploadFile,
) -> dict:
    """Validate and save all three analysis documents."""

    expected_extensions = {
        "boq_file": {".xlsx", ".xlsm"},
        "corrigendum_file": {".pdf"},
        "original_tender_file": {".pdf"},
    }

    files = {
        "boq_file": boq_file,
        "corrigendum_file": corrigendum_file,
        "original_tender_file": original_tender_file,
    }

    uploaded_paths = {}

    for field_name, file in files.items():
        extension = Path(file.filename or "").suffix.lower()

        if extension not in expected_extensions[field_name]:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid file type for {field_name}.",
            )

        uploaded_paths[field_name] = await save_uploaded_file(file)

    return uploaded_paths


def generate_report(
    uploaded_paths: dict,
    original_filenames: dict,
) -> dict:
    """Generate the consolidated tender analysis report."""

    return generate_tender_analysis_report(
        boq_file=str(uploaded_paths["boq_file"]),
        corrigendum_file=str(uploaded_paths["corrigendum_file"]),
        original_tender_file=str(
            uploaded_paths["original_tender_file"]
        ),
        original_filenames=original_filenames,
    )


def get_original_filenames(
    boq_file: UploadFile,
    corrigendum_file: UploadFile,
    original_tender_file: UploadFile,
) -> dict:
    """Collect the original uploaded document filenames."""

    return {
        "boq": Path(boq_file.filename or "BOQ").name,
        "corrigendum": Path(
            corrigendum_file.filename or "Corrigendum"
        ).name,
        "original_tender": Path(
            original_tender_file.filename or "Original Tender"
        ).name,
    }


@router.post("/upload")
async def upload_documents(
    files: list[UploadFile] = File(...),
):
    """Upload and store documents."""

    uploaded_files = []

    for file in files:
        destination = await save_uploaded_file(file)

        uploaded_files.append({
            "original_filename": file.filename,
            "stored_filename": destination.name,
            "size_bytes": destination.stat().st_size,
            "status": "uploaded",
        })

    return {
        "message": "Documents uploaded successfully",
        "total_files": len(uploaded_files),
        "files": uploaded_files,
    }


@router.post("/analyze")
async def analyze_tender_documents(
    boq_file: UploadFile = File(...),
    corrigendum_file: UploadFile = File(...),
    original_tender_file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Analyze documents and save successful analysis to database."""

    uploaded_paths = await prepare_analysis_files(
        boq_file,
        corrigendum_file,
        original_tender_file,
    )

    original_filenames = get_original_filenames(
        boq_file,
        corrigendum_file,
        original_tender_file,
    )

    try:
        report = generate_report(
            uploaded_paths,
            original_filenames,
        )

        analysis_id = str(uuid4())

        analysis_record = TenderAnalysis(
            analysis_id=analysis_id,
            boq_filename=original_filenames["boq"],
            corrigendum_filename=original_filenames["corrigendum"],
            original_tender_filename=original_filenames["original_tender"],
            report_json=json.dumps(
                report,
                ensure_ascii=False,
            ),
        )

        db.add(analysis_record)
        db.commit()
        db.refresh(analysis_record)

        return {
            "message": "Tender analysis completed and saved successfully",
            "analysis_id": analysis_id,
            "report": report,
        }

    except (ValueError, FileNotFoundError, RuntimeError) as error:
        db.rollback()
        raise HTTPException(
            status_code=422,
            detail=f"Tender analysis failed: {error}",
        ) from error

    except Exception as error:
        db.rollback()
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Unexpected analysis error: {error}",
        ) from error


@router.post("/analyze/export")
async def export_tender_analysis_report(
    boq_file: UploadFile = File(...),
    corrigendum_file: UploadFile = File(...),
    original_tender_file: UploadFile = File(...),
):
    """Generate and download the analysis report as JSON."""

    uploaded_paths = await prepare_analysis_files(
        boq_file,
        corrigendum_file,
        original_tender_file,
    )

    original_filenames = get_original_filenames(
        boq_file,
        corrigendum_file,
        original_tender_file,
    )

    try:
        report = generate_report(
            uploaded_paths,
            original_filenames,
        )

        report_json = json.dumps(
            report,
            indent=4,
            ensure_ascii=False,
        )

        report_stream = BytesIO(
            report_json.encode("utf-8")
        )

        return StreamingResponse(
            report_stream,
            media_type="application/json",
            headers={
                "Content-Disposition": (
                    'attachment; filename="tenderiq_analysis_report.json"'
                )
            },
        )

    except (ValueError, FileNotFoundError, RuntimeError) as error:
        raise HTTPException(
            status_code=422,
            detail=f"Report export failed: {error}",
        ) from error

    except Exception as error:
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Unexpected export error: {error}",
        ) from error


@router.post("/analyze/export/pdf")
async def export_tender_analysis_pdf(
    boq_file: UploadFile = File(...),
    corrigendum_file: UploadFile = File(...),
    original_tender_file: UploadFile = File(...),
):
    """Generate and download the tender analysis report as PDF."""

    uploaded_paths = await prepare_analysis_files(
        boq_file,
        corrigendum_file,
        original_tender_file,
    )

    original_filenames = get_original_filenames(
        boq_file,
        corrigendum_file,
        original_tender_file,
    )

    try:
        report = generate_report(
            uploaded_paths,
            original_filenames,
        )

        pdf_stream = generate_pdf_report(report)

        return StreamingResponse(
            pdf_stream,
            media_type="application/pdf",
            headers={
                "Content-Disposition": (
                    'attachment; filename="tenderiq_analysis_report.pdf"'
                )
            },
        )

    except (ValueError, FileNotFoundError, RuntimeError) as error:
        raise HTTPException(
            status_code=422,
            detail=f"PDF export failed: {error}",
        ) from error

    except Exception as error:
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Unexpected PDF export error: {error}",
        ) from error


@router.get("/history")
def get_analysis_history(
    db: Session = Depends(get_db),
):
    """Return all previously saved tender analyses."""

    analyses = (
        db.query(TenderAnalysis)
        .order_by(TenderAnalysis.created_at.desc())
        .all()
    )

    return {
        "total": len(analyses),
        "analyses": [
            {
                "analysis_id": item.analysis_id,
                "created_at": item.created_at.isoformat(),
                "boq_filename": item.boq_filename,
                "corrigendum_filename": item.corrigendum_filename,
                "original_tender_filename": item.original_tender_filename,
                "report_title": json.loads(
                    item.report_json
                ).get("report_title"),
            }
            for item in analyses
        ],
    }


@router.get("/history/{analysis_id}")
def get_analysis_by_id(
    analysis_id: str,
    db: Session = Depends(get_db),
):
    """Return one previously saved analysis report."""

    analysis = (
        db.query(TenderAnalysis)
        .filter(TenderAnalysis.analysis_id == analysis_id)
        .first()
    )

    if analysis is None:
        raise HTTPException(
            status_code=404,
            detail="Analysis record not found.",
        )

    return {
        "analysis_id": analysis.analysis_id,
        "created_at": analysis.created_at.isoformat(),
        "report": json.loads(analysis.report_json),
    }

