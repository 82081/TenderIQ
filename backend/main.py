import os
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.documents import router as documents_router
from backend.database import Base, engine
from backend.models import TenderAnalysis  # Register model in SQLAlchemy metadata

app = FastAPI(
    title="TenderIQ API",
    description="AI-powered Tender Requirement Extraction System",
    version="1.0.0",
)

# Allow the React frontend to communicate with FastAPI
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://tender-iq-rho.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routes
app.include_router(documents_router)


@app.on_event("startup")
def initialize_database():
    Base.metadata.create_all(bind=engine)


@app.get("/")
def root():
    return {
        "message": "Welcome to TenderIQ API",
        "status": "running",
    }


@app.get("/api/v1/health")
def health_check():
    return {
        "status": "healthy",
        "service": "TenderIQ Backend",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

