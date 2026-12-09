"""Stage 2 - NORMALISE: clean the raw text so every file looks the same.

Important: this stage keeps line breaks (headings are found from them later)
and does NOT remove the metadata header. Stage 3 reads that header first.
"""
import re
import unicodedata

from knowledgehub.schemas.documents import Document, make_issue

# Footer that every pack document ends with. It is noise for retrieval.
FOOTER_PATTERN = re.compile(r"Training-data notice:.*", re.DOTALL)

# Template placeholders such as {date} or {outcome} that were never filled in
PLACEHOLDER_PATTERN = re.compile(r"\{[A-Za-z_]+\}")

# Invisible characters PDFs often contain: zero-width spaces, soft hyphen, BOM
INVISIBLE_CHARS = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u00ad\ufeff"), None)


def normalise_text(text: str) -> str:
    """Clean one string. Pure function, easy to unit-test."""
    text = unicodedata.normalize("NFKC", text)   # ligatures (fi), odd spaces -> plain forms
    text = text.translate(INVISIBLE_CHARS)       # delete invisible characters
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[^\S\n]+", " ", text)        # runs of spaces/tabs -> one space (keeps \n)
    text = "\n".join(line.strip() for line in text.split("\n"))
    text = re.sub(r"\n{3,}", "\n\n", text)       # at most one blank line in a row
    text = FOOTER_PATTERN.sub("", text)          # drop the training-data notice
    return text.strip()


def normalise_documents(documents: list[Document]) -> tuple[list[Document], list[dict]]:
    """Clean every page. Returns (documents, issues).

    - Pages that are empty after cleaning (e.g. footer-only) are dropped quietly.
    - Unfilled {placeholders} produce a WARNING (the file is still indexed).
    """
    cleaned: list[Document] = []
    issues: list[dict] = []
    warned_files: set[str] = set()

    for doc in documents:
        text = normalise_text(doc.page_content)
        if not text:
            continue

        source_file = doc.metadata["source_file"]
        placeholders = sorted(set(PLACEHOLDER_PATTERN.findall(text)))
        if placeholders and source_file not in warned_files:
            warned_files.add(source_file)   # one warning per file, not per page
            issues.append(make_issue(
                source_file, "normalise", "warning",
                f"unresolved template placeholder(s): {', '.join(placeholders)}"))

        cleaned.append(Document(page_content=text, metadata=dict(doc.metadata)))
    return cleaned, issues
