import json

from app.services.benchmark_validator import (
    export_benchmark_dataset_csv,
    export_benchmark_dataset_jsonl,
    parse_benchmark_file_content,
    validate_benchmark_records,
)


class TestBenchmarkValidator:
    def test_valid_benchmark_records(self):
        records = [
            {
                "id": "rec_001",
                "task_id": "task_1",
                "worker_id": "worker_1",
                "prompt": "Explain solar panels.",
                "answer": "Solar panels convert photon energy into DC electricity.",
                "is_contaminated": False,
                "ground_truth_label": "clean",
                "seconds_spent": 45.0,
            },
            {
                "id": "rec_002",
                "task_id": "task_1",
                "worker_id": "worker_2",
                "prompt": "Explain solar panels.",
                "answer": "Solar panels cnry_test123 convert photon energy.",
                "is_contaminated": True,
                "ground_truth_label": "marker_contamination",
                "expected_marker": "cnry_test123",
                "seconds_spent": 12.0,
            },
        ]
        validated, errors = validate_benchmark_records(records)
        assert len(errors) == 0
        assert len(validated) == 2
        assert validated[0]["is_contaminated"] is False
        assert validated[1]["is_contaminated"] is True
        assert validated[1]["expected_marker"] == "cnry_test123"

    def test_row_level_validation_errors(self):
        malformed = [
            {
                "id": "rec_dup",
                "task_id": "task_1",
                "worker_id": "w1",
                "prompt": "Prompt 1",
                "answer": "",  # Empty answer error
                "is_contaminated": "invalid_bool",  # Invalid boolean error
            },
            {
                "id": "rec_dup",  # Duplicate ID error
                "task_id": "",  # Missing task_id error
                "worker_id": "w2",
                "prompt": "",  # Missing prompt error
                "answer": "Valid text",
                "is_contaminated": True,
                "ground_truth_label": "unsupported_label",  # Unsupported label error
                "seconds_spent": -10.0,  # Negative duration error
            },
        ]
        _, errors = validate_benchmark_records(malformed)
        assert len(errors) >= 5
        error_text = " ".join(errors)
        assert "Empty 'answer'" in error_text or "Missing or empty 'answer'" in error_text
        assert "Invalid boolean 'is_contaminated'" in error_text
        assert "Duplicate record id" in error_text
        assert "Missing required 'task_id'" in error_text
        assert "Unsupported ground_truth_label" in error_text
        assert "'seconds_spent' must be non-negative" in error_text

    def test_parse_csv_file_content(self):
        csv_text = (
            "task_id,worker_id,prompt,answer,is_contaminated,ground_truth_label,seconds_spent\n"
            "t1,w1,Explain tides,Tides are caused by lunar gravity,0,clean,30.0\n"
            "t1,w2,Explain tides,Tides cnry_leak gravity,1,marker_contamination,15.0\n"
        )
        validated, errors = parse_benchmark_file_content(csv_text.encode("utf-8"), "test.csv")
        assert len(errors) == 0
        assert len(validated) == 2
        assert validated[0]["is_contaminated"] is False
        assert validated[1]["is_contaminated"] is True

    def test_parse_jsonl_file_content(self):
        jsonl_lines = [
            json.dumps(
                {
                    "task_id": "t1",
                    "worker_id": "w1",
                    "prompt": "P1",
                    "answer": "A1",
                    "is_contaminated": False,
                }
            ),
            json.dumps(
                {
                    "task_id": "t1",
                    "worker_id": "w2",
                    "prompt": "P1",
                    "answer": "A2",
                    "is_contaminated": True,
                }
            ),
        ]
        jsonl_text = "\n".join(jsonl_lines)
        validated, errors = parse_benchmark_file_content(
            jsonl_text.encode("utf-8"), "benchmark.jsonl"
        )
        assert len(errors) == 0
        assert len(validated) == 2

    def test_formula_injection_defense_in_csv_export(self):
        """Phase 11: Exported CSV must escape leading =, +, -, @, \\t, \\r characters."""
        dangerous_records = [
            {
                "id": "rec_safe",
                "task_id": "t1",
                "worker_id": "w1",
                "prompt": "=cmd|' /C calc'!A0",  # Formula injection attempt in prompt
                "answer": "@SUM(1+1)*cmd|' /C notepad'!A0",  # Formula injection attempt in answer
                "is_contaminated": True,
                "ground_truth_label": "marker_contamination",
                "scenario_category": "+dangerous_calc",
            }
        ]
        csv_out = export_benchmark_dataset_csv(dangerous_records)
        lines = csv_out.strip().splitlines()
        data_line = lines[1]
        # In CSV, dangerous fields must start with single quote
        assert "'=cmd|" in data_line
        assert "'@SUM(" in data_line
        assert "'+dangerous_calc" in data_line

    def test_jsonl_export(self):
        records = [
            {
                "id": "r1",
                "task_id": "t1",
                "worker_id": "w1",
                "answer": "ans1",
                "is_contaminated": False,
            },
            {
                "id": "r2",
                "task_id": "t1",
                "worker_id": "w2",
                "answer": "ans2",
                "is_contaminated": True,
            },
        ]
        jsonl_out = export_benchmark_dataset_jsonl(records)
        parsed = [json.loads(line) for line in jsonl_out.splitlines()]
        assert len(parsed) == 2
        assert parsed[0]["id"] == "r1"
        assert parsed[1]["id"] == "r2"
