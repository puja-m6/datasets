"""Run load -> normalise -> metadata and print what happened (no embeddings, no Chroma).

    python scripts/check_loading.py            # the 19 real PDFs
    python scripts/check_loading.py --rejected # the broken samples
"""
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))      # lets us `import knowledgehub`

from knowledgehub.config.settings import REJECTED_DIR
from knowledgehub.ingestion.loaders import load_documents
from knowledgehub.ingestion.metadata import attach_and_validate_metadata
from knowledgehub.ingestion.normalizer import normalise_documents

if "--rejected" in sys.argv:
    # None = accept any source_type; .txt is allowed because the samples are text files
    docs, issues = load_documents(folders={None: REJECTED_DIR}, extensions={".pdf", ".txt"})
else:
    docs, issues = load_documents()

docs, more = normalise_documents(docs)
issues += more
docs, more = attach_and_validate_metadata(docs)
issues += more

files = {d.metadata["source_file"]: d.metadata for d in docs}
print(f"\nValid files: {len(files)}   Pages kept: {len(docs)}")
print("By source type:", dict(Counter(m["source_type"] for m in files.values())))

print("\nIssues:")
for i in issues:
    print(f"  [{i['severity'].upper():7}] {i['file']}  ({i['stage']})  {i['reason']}")
if not issues:
    print("  none")

if "--rejected" not in sys.argv and docs:
    print("\nFirst valid document:")
    first = docs[0]
    print("  metadata:", first.metadata)
    print("  text starts:", repr(first.page_content[:150]))
