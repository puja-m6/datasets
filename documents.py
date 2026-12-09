"""Small data containers shared by every ingestion stage."""
from dataclasses import dataclass, field


@dataclass
class Document:
    """One piece of text plus the facts about where it came from.

    page_content : the text itself
    metadata     : a flat dict (source_file, page, document_id, ...).
                   Values must be str/int/float/bool because ChromaDB rejects
                   None and nested objects.

    The attribute names match LangChain's Document, so it is easy to switch later.
    """
    page_content: str
    metadata: dict = field(default_factory=dict)


def make_issue(file: str, stage: str, severity: str, reason: str) -> dict:
    """A problem found while ingesting one file.

    severity 'error'   -> the file is rejected and not indexed.
    severity 'warning' -> the file is still indexed, but we record the concern.
    These dicts end up in the ingestion report (filename + reason).
    """
    return {"file": file, "stage": stage, "severity": severity, "reason": reason}
