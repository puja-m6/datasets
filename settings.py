from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv()

# Project root = the KnowledgeHub folder
ROOT_DIR = Path(__file__).resolve().parents[3]

RAW_DIR = ROOT_DIR / "data" / "raw"
REJECTED_DIR = ROOT_DIR / "data" / "rejected_samples"
CHROMA_DIR = ROOT_DIR / "storage" / "chroma_db"

COLLECTION_NAME = "knowledgehub_claims"

SOURCE_FOLDERS = {
    "policy": RAW_DIR / "policies",
    "sop": RAW_DIR / "sops",
    "historical_claim": RAW_DIR / "historical_claims",
}

# PDFs are the source of truth: they carry the metadata block.
# The TXT copies have no metadata, so they are not ingested.
SUPPORTED_EXTENSIONS = {".pdf"}

# Header field order exactly as it appears in each PDF (used by the parser)
HEADER_FIELDS_BY_TYPE = {
    "policy": ["document_id", "source_type", "policy_type", "effective_date",
               "expiry_date", "version", "department", "access_level"],
    "sop": ["document_id", "source_type", "department", "effective_date",
            "version", "access_level"],
    "historical_claim": ["document_id", "source_type", "created_date",
                         "version", "department", "access_level"],
}

# Required fields per source type (from dataset_manifest.json)
REQUIRED_METADATA_BY_TYPE = {
    "policy": ["document_id", "source_type", "title", "effective_date",
               "expiry_date", "version", "department", "access_level"],
    "sop": ["document_id", "source_type", "title", "effective_date",
            "version", "department", "access_level"],
    "historical_claim": ["document_id", "source_type", "title", "created_date",
                         "version", "department", "access_level"],
}

# Kept on the chunk if present, but never causes a rejection
OPTIONAL_METADATA = ["policy_type"]

DATE_FIELDS = ["effective_date", "expiry_date", "created_date"]
ALLOWED_SOURCE_TYPES = set(SOURCE_FOLDERS)
ALLOWED_ACCESS_LEVELS = {"shared", "claims_officer", "claims_reviewer"}

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
EMBEDDING_MODEL = os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001")