"""Stage 3 - METADATA: read the header block, validate it, attach it to every page.

Each PDF starts like this (after the title and a one-line subtitle):

    document_id source_type department effective_date version access_level
    SOP-003     sop         Motor Assessment 2026-01-01 1.0 claims_officer

i.e. a row of field NAMES followed by a row of VALUES. Policies split the
table in two rows (the second row is just access_level). The text extractor
may flatten the table into one line, so the parser reads *words*, not lines.

Rule from the brief: never invent a value. Missing or malformed -> reject.
"""
import re
from datetime import date

from knowledgehub.config.settings import (
    ALLOWED_ACCESS_LEVELS,
    ALLOWED_SOURCE_TYPES,
    DATE_FIELDS,
    OPTIONAL_METADATA,
    REQUIRED_METADATA_BY_TYPE,
)
from knowledgehub.schemas.documents import Document, make_issue

# Every field name that can appear in a header
HEADER_LABELS = {
    "document_id", "source_type", "policy_type", "effective_date", "expiry_date",
    "created_date", "version", "department", "access_level",
}

# Fields whose value can be several words (e.g. department "Motor Assessment")
MULTI_WORD_LABELS = {"department", "policy_type"}

# How to recognise the first word of the NEXT value. A multi-word value keeps
# taking words until it meets one of these. It stays loose on purpose (e.g. it
# accepts 01/01/2026) so bad dates reach the validator and get a clear message.
DATE_SHAPED = re.compile(r"^\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}$")
VERSION_SHAPED = re.compile(r"^\d+(\.\d+)+$")
STOP_BEFORE = {
    "effective_date": DATE_SHAPED, "expiry_date": DATE_SHAPED,
    "created_date": DATE_SHAPED, "version": VERSION_SHAPED,
}

STRICT_ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SUBTITLE_MARKER = "Northstar Assurance"


# --------------------------------------------------------------------------
# 1. Parsing
# --------------------------------------------------------------------------
def parse_header(text: str) -> tuple[dict, str, str]:
    """Split page-1 text into (header_fields, body_text, title).

    header_fields : {"document_id": "POL-001", ...}  (empty dict if no header)
    body_text     : everything AFTER the header, with its line breaks intact
    title         : text before the 'Northstar Assurance | ...' subtitle
    """
    tokens = list(re.finditer(r"\S+", text))          # every word + its position
    words = [t.group() for t in tokens]

    # Header starts at the first word 'document_id'
    try:
        i = words.index("document_id")
    except ValueError:
        return {}, text, ""

    title_zone = text[: tokens[i].start()]
    title = title_zone.split(SUBTITLE_MARKER)[0]
    title = " ".join(title.split())                   # collapse whitespace/newlines

    header: dict[str, str] = {}
    header_end = tokens[i].start()
    n = len(words)

    # A "run" = several field names in a row, then their values in the same order.
    while i < n and words[i] in HEADER_LABELS:
        labels = []
        while i < n and words[i] in HEADER_LABELS:
            labels.append(words[i])
            i += 1

        for j, label in enumerate(labels):
            if i < n and words[i] not in HEADER_LABELS:
                value = [words[i]]
                i += 1
                # Multi-word value: keep going until the next value's shape appears
                if label in MULTI_WORD_LABELS and j + 1 < len(labels):
                    stop = STOP_BEFORE.get(labels[j + 1])
                    while stop and i < n and not stop.match(words[i]) \
                            and words[i] not in HEADER_LABELS:
                        value.append(words[i])
                        i += 1
                header[label] = " ".join(value)
                header_end = tokens[i - 1].end()
            else:
                header[label] = ""                    # a name with no value

    body = text[header_end:].strip()
    return header, body, title


# --------------------------------------------------------------------------
# 2. Validation
# --------------------------------------------------------------------------
def _is_valid_iso_date(value: str) -> bool:
    """True only for real calendar dates written as YYYY-MM-DD."""
    if not STRICT_ISO_DATE.match(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:                                # e.g. 2026-02-31
        return False
    return True


def validate_metadata(metadata: dict, expected_source_type: str | None = None) -> list[str]:
    """Return a list of problems. An EMPTY list means the metadata is valid."""
    problems: list[str] = []

    source_type = str(metadata.get("source_type", "")).strip()
    if source_type not in ALLOWED_SOURCE_TYPES:
        problems.append(f"invalid or missing source_type: {source_type!r}")
        source_type = expected_source_type or ""      # still check fields if we know the folder
    elif expected_source_type and source_type != expected_source_type:
        problems.append(f"source_type {source_type!r} does not match its folder "
                        f"(expected {expected_source_type!r})")

    for name in REQUIRED_METADATA_BY_TYPE.get(source_type, []):
        if not str(metadata.get(name, "")).strip():
            problems.append(f"missing field: {name}")

    for name in DATE_FIELDS:
        value = str(metadata.get(name, "")).strip()
        if value and not _is_valid_iso_date(value):
            problems.append(f"invalid ISO date in {name}: {value!r} (expected YYYY-MM-DD)")

    access = str(metadata.get("access_level", "")).strip()
    if access and access not in ALLOWED_ACCESS_LEVELS:
        problems.append(f"invalid access_level: {access!r} "
                        f"(allowed: {', '.join(sorted(ALLOWED_ACCESS_LEVELS))})")

    start, end = metadata.get("effective_date", ""), metadata.get("expiry_date", "")
    if _is_valid_iso_date(start) and _is_valid_iso_date(end) and end < start:
        problems.append(f"expiry_date {end} is before effective_date {start}")

    return problems


# --------------------------------------------------------------------------
# 3. Attach to documents
# --------------------------------------------------------------------------
def attach_and_validate_metadata(documents: list[Document]) -> tuple[list[Document], list[dict]]:
    """Give every page of a valid file its metadata; reject invalid files.

    Returns (valid_documents, issues). Rejected files never reach the index.
    """
    # Group pages by file, keeping the original order
    files: dict[str, list[Document]] = {}
    for doc in documents:
        files.setdefault(doc.metadata["source_file"], []).append(doc)

    valid: list[Document] = []
    issues: list[dict] = []
    seen_ids: dict[str, str] = {}                     # document_id -> file that owns it

    for source_file, pages in files.items():
        pages.sort(key=lambda d: d.metadata["page"])
        first = pages[0]                              # the header lives on page 1
        expected_type = first.metadata.get("expected_source_type")

        header, body, title = parse_header(first.page_content)
        if not header:
            issues.append(make_issue(source_file, "metadata", "error",
                                     "no metadata header block found"))
            continue

        metadata = {k: v.strip() for k, v in header.items() if v.strip()}
        if title:
            metadata["title"] = title

        problems = validate_metadata(metadata, expected_type)

        # Deterministic chunk IDs are built from document_id, so it must be unique
        doc_id = metadata.get("document_id", "")
        if doc_id and doc_id in seen_ids:
            problems.append(f"duplicate document_id {doc_id!r} (already used by {seen_ids[doc_id]})")

        if problems:
            issues.append(make_issue(source_file, "metadata", "error", "; ".join(problems)))
            continue
        seen_ids[doc_id] = source_file

        # Keep only known fields, so stray header text never becomes metadata
        keep = set(REQUIRED_METADATA_BY_TYPE[metadata["source_type"]]) | set(OPTIONAL_METADATA)
        clean_meta = {k: v for k, v in metadata.items() if k in keep}

        kept_pages = 0
        for page in pages:
            content = body if page is first else page.page_content
            if not content.strip():
                continue                              # page 1 may hold only the header
            kept_pages += 1
            valid.append(Document(
                page_content=content,
                metadata={
                    **clean_meta,
                    "source_file": source_file,
                    "page": page.metadata["page"],
                    "content_hash": page.metadata["content_hash"],
                },
            ))
        if kept_pages == 0:
            issues.append(make_issue(source_file, "metadata", "error",
                                     "no body text after the metadata header"))
    return valid, issues
