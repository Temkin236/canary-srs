import csv
import io
import json
import uuid
from typing import Any, Dict, List, Optional, Tuple

VALID_GROUND_TRUTH_LABELS = {
    "clean",
    "marker_contamination",
    "duplicate_contamination",
    "similarity_contamination",
    "velocity_anomaly",
    "mixed_evidence",
}


def parse_boolean_value(val: Any) -> Optional[bool]:
    if isinstance(val, bool):
        return val
    if val is None:
        return None
    s = str(val).strip().lower()
    if s in ("true", "1", "t", "yes", "y", "contaminated", "positive"):
        return True
    if s in ("false", "0", "f", "no", "n", "clean", "negative"):
        return False
    return None


def validate_benchmark_records(
    raw_records: List[Dict[str, Any]],
) -> Tuple[List[Dict[str, Any]], List[str]]:
    """
    Validates benchmark records against the ground-truth schema (Phase 4).
    Returns (validated_records, validation_errors).
    Row-level validation ensures malformed entries are surfaced clearly to the reviewer.
    """
    validated: List[Dict[str, Any]] = []
    errors: List[str] = []

    if not raw_records:
        return [], ["Dataset contains no records."]

    seen_ids = set()

    for idx, row in enumerate(raw_records, start=1):
        row_id = str(row.get("id") or f"bench_rec_{uuid.uuid4().hex[:12]}")
        if row_id in seen_ids:
            errors.append(f"Row {idx}: Duplicate record id '{row_id}'.")
        seen_ids.add(row_id)

        task_id = str(row.get("task_id", "")).strip()
        if not task_id:
            errors.append(f"Row {idx}: Missing required 'task_id'.")

        worker_id = str(row.get("worker_id", "")).strip()
        if not worker_id:
            errors.append(f"Row {idx}: Missing required 'worker_id'.")

        prompt = str(row.get("prompt", "")).strip()
        if not prompt:
            errors.append(f"Row {idx}: Missing required 'prompt'.")

        answer = str(row.get("answer", "")).strip()
        if not answer:
            errors.append(f"Row {idx}: Missing or empty 'answer'.")

        raw_contaminated = row.get("is_contaminated")
        if raw_contaminated is None:
            raw_contaminated = row.get("ground_truth_contaminated")

        is_contaminated = parse_boolean_value(raw_contaminated)
        if is_contaminated is None:
            errors.append(
                f"Row {idx}: Invalid boolean 'is_contaminated' ('{raw_contaminated}'). "
                "Accepted values: true, false, 1, 0."
            )

        ground_truth_label = str(row.get("ground_truth_label", "")).strip().lower()
        if not ground_truth_label:
            ground_truth_label = "marker_contamination" if is_contaminated else "clean"
        elif ground_truth_label not in VALID_GROUND_TRUTH_LABELS:
            errors.append(
                f"Row {idx}: Unsupported ground_truth_label '{ground_truth_label}'. "
                f"Must be one of: {', '.join(sorted(VALID_GROUND_TRUTH_LABELS))}."
            )

        # Optional fields
        seconds_spent = None
        raw_seconds = row.get("seconds_spent")
        if raw_seconds is not None and str(raw_seconds).strip() != "":
            try:
                seconds_spent = float(raw_seconds)
                if seconds_spent < 0:
                    errors.append(f"Row {idx}: 'seconds_spent' must be non-negative.")
            except (ValueError, TypeError):
                errors.append(
                    f"Row {idx}: Invalid numeric format for 'seconds_spent': '{raw_seconds}'."
                )

        # Reference answers parsing if supplied as JSON string in CSV
        ref_answers = row.get("reference_answers", [])
        if isinstance(ref_answers, str) and ref_answers.strip():
            try:
                ref_answers = json.loads(ref_answers)
            except Exception:
                ref_answers = []

        validated.append(
            {
                "id": row_id,
                "task_id": task_id,
                "worker_id": worker_id,
                "prompt": prompt,
                "answer": answer,
                "seconds_spent": seconds_spent,
                "submitted_at": row.get("submitted_at"),
                "expected_marker": row.get("expected_marker"),
                "reference_answers": ref_answers if isinstance(ref_answers, list) else [],
                "ground_truth_label": ground_truth_label,
                "is_contaminated": bool(is_contaminated),
                "scenario_category": row.get("scenario_category", ground_truth_label),
                "applicable_checks": row.get(
                    "applicable_checks", ["marker", "similarity", "duplicates", "speed"]
                ),
                "notes": row.get("notes"),
            }
        )

    return validated, errors


def parse_benchmark_file_content(
    content_bytes: bytes, filename: str
) -> Tuple[List[Dict[str, Any]], List[str]]:
    """
    Parses and decodes raw uploaded CSV or JSONL bytes into raw record dictionaries.
    """
    errors: List[str] = []
    records: List[Dict[str, Any]] = []

    try:
        text = content_bytes.decode("utf-8")
    except UnicodeDecodeError:
        return [], ["File must be UTF-8 encoded text."]

    lower_name = filename.lower()

    if lower_name.endswith(".jsonl") or lower_name.endswith(".json"):
        for line_no, line in enumerate(text.splitlines(), start=1):
            line_str = line.strip()
            if not line_str:
                continue
            try:
                item = json.loads(line_str)
                if isinstance(item, dict):
                    records.append(item)
                else:
                    errors.append(f"Line {line_no}: JSON record must be an object.")
            except Exception as e:
                errors.append(f"Line {line_no}: Malformed JSON syntax: {e}")
    else:  # Assume CSV
        try:
            reader = csv.DictReader(io.StringIO(text))
            for row in reader:
                records.append(dict(row))
        except Exception as e:
            return [], [f"Failed to parse CSV: {e}"]

    if errors:
        return [], errors

    return validate_benchmark_records(records)


def export_benchmark_dataset_csv(records: List[Dict[str, Any]]) -> str:
    """Exports benchmark records to CSV format with formula injection defenses."""
    output = io.StringIO()
    writer = csv.writer(output)
    headers = [
        "id",
        "task_id",
        "worker_id",
        "prompt",
        "answer",
        "seconds_spent",
        "expected_marker",
        "is_contaminated",
        "ground_truth_label",
        "scenario_category",
    ]
    writer.writerow(headers)

    for r in records:
        row = []
        for h in headers:
            val = r.get(h)
            if val is None:
                row.append("")
            else:
                s_val = str(val)
                # Formula injection defense: escape leading =, +, -, @, \t, \r
                if s_val and s_val[0] in ("=", "+", "-", "@", "\t", "\r"):
                    s_val = f"'{s_val}"
                row.append(s_val)
        writer.writerow(row)

    return output.getvalue()


def export_benchmark_dataset_jsonl(records: List[Dict[str, Any]]) -> str:
    """Exports benchmark records to line-delimited JSON (JSONL)."""
    return "\n".join(json.dumps(r) for r in records)
