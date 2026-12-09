"""Stage 1 - LOAD: read files from disk into Document objects (one per page).

This stage only reads. It does not clean text or judge metadata.
It reports files it cannot use (unreadable, empty) instead of crashing.
"""
import hashlib
from pathlib import Path

from pypdf import PdfReader

from knowledgehub.config.settings import SOURCE_FOLDERS, SUPPORTED_EXTENSIONS
from knowledgehub.schemas.documents import Document, make_issue


def _read_pdf(path: Path) -> list[str]:
    """Return the text of each PDF page as a list of strings."""
    reader = PdfReader(str(path))
    if reader.is_encrypted:
        raise ValueError("PDF is encrypted")
    # extract_text() can return None/"" for image-only pages, so use `or ""`
    return [(page.extract_text() or "") for page in reader.pages]


def _read_text(path: Path) -> list[str]:
    """A text file is treated as a single 'page'."""
    return [path.read_text(encoding="utf-8")]


# Which reader handles which extension. Adding DOCX later = one more entry.
READERS = {".pdf": _read_pdf, ".txt": _read_text, ".md": _read_text}


def _file_hash(path: Path) -> str:
    """SHA-256 of the raw file bytes.

    Stored on every chunk later. If the hash is unchanged on re-ingestion we
    skip the file; if it changed we replace its chunks (no duplicates).
    """
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_documents(folders: dict | None = None,
                   extensions: set | None = None) -> tuple[list[Document], list[dict]]:
    """Load every supported file from the given folders.

    folders    : {expected_source_type or None: folder_path}.
                 Default = the three corpus folders in settings.
                 The key is the source_type we EXPECT for that folder, so a
                 policy PDF dropped into the sops folder gets caught later.
                 Use None as the key when any type is acceptable
                 (used for the rejected-samples demo).
    extensions : which file types to read. Default = {".pdf"}.

    Returns (documents, issues).
    """
    folders = folders if folders is not None else SOURCE_FOLDERS
    extensions = extensions if extensions is not None else SUPPORTED_EXTENSIONS

    documents: list[Document] = []
    issues: list[dict] = []

    for expected_type, folder in folders.items():
        folder = Path(folder)
        if not folder.is_dir():
            issues.append(make_issue(str(folder), "load", "error", "folder not found"))
            continue

        # sorted() makes the order the same on every run -> deterministic IDs later
        for path in sorted(folder.iterdir()):
            if not path.is_file() or path.suffix.lower() not in extensions:
                continue
            try:
                pages = READERS[path.suffix.lower()](path)
                if not any(p.strip() for p in pages):
                    issues.append(make_issue(path.name, "load", "error",
                                             "empty file (no extractable text)"))
                    continue
                digest = _file_hash(path)
            except Exception as exc:  # one bad file must not stop the whole run
                issues.append(make_issue(path.name, "load", "error",
                                         f"unreadable: {type(exc).__name__}: {exc}"))
                continue

            for page_number, text in enumerate(pages, start=1):
                documents.append(Document(
                    page_content=text,
                    metadata={
                        "source_file": path.name,
                        "page": page_number,            # 1-based page number
                        "content_hash": digest,
                        "expected_source_type": expected_type,  # removed in stage 3
                    },
                ))
    return documents, issues
