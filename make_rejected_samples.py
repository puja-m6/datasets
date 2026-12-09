"""Create deliberately broken documents in data/rejected_samples/.

Each file copies the real header layout, but breaks ONE thing. They test that
the pipeline rejects bad input with the filename and a clear reason.
They live outside data/raw/ so they never change the count of 19 valid documents.
Run:  python scripts/make_rejected_samples.py
"""
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "data" / "rejected_samples"
OUT.mkdir(parents=True, exist_ok=True)

BODY = ("1. Insuring agreement\nThe insurer provides own-damage cover for accidental "
        "damage during the period of insurance.\n")

POLICY_TITLE = "Sample Broken Policy\nNorthstar Assurance | Synthetic sample for rejection tests.\n"
CLAIM_TITLE = "Historical Claim Summary BAD-002\nNorthstar Assurance | Synthetic sample for rejection tests.\n"

SAMPLES = {
    # 1. policy header WITHOUT the expiry_date column (required for policies)
    "bad_policy_missing_expiry.txt": POLICY_TITLE +
        "document_id source_type policy_type effective_date version department\n"
        "BAD-001 policy Comprehensive 2026-01-01 1.0 motor_claims\n"
        "access_level claims_officer\n" + BODY,

    # 2. historical claim header WITHOUT created_date
    "bad_claim_missing_created_date.txt": CLAIM_TITLE +
        "document_id source_type version department access_level\n"
        "BAD-002 historical_claim 1.0 motor_claims claims_reviewer\n"
        "Case profile\nClaim type: motor.\n",

    # 3. date written as 01/01/2026 instead of ISO 2026-01-01
    "bad_date_format.txt": POLICY_TITLE +
        "document_id source_type policy_type effective_date expiry_date version department\n"
        "BAD-003 policy Comprehensive 01/01/2026 2026-12-31 1.0 motor_claims\n"
        "access_level claims_officer\n" + BODY,

    # 4. access_level not in {shared, claims_officer, claims_reviewer}
    "bad_access_level.txt": POLICY_TITLE +
        "document_id source_type policy_type effective_date expiry_date version department\n"
        "BAD-004 policy Comprehensive 2026-01-01 2026-12-31 1.0 motor_claims\n"
        "access_level everyone\n" + BODY,

    # 5. no metadata header at all
    "bad_no_header.txt": "Sample Policy Without Header\n" + BODY,

    # 6. completely empty file
    "bad_empty.txt": "",
}

for name, content in SAMPLES.items():
    (OUT / name).write_text(content, encoding="utf-8")
    print("created", OUT / name)
