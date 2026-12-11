import unicodedata

from app.services.provenance import (
    compute_canonical_sha256,
    compute_content_sha256,
)


def test_content_sha256_deterministic():
    content_a = b"task_id,worker_id,prompt,answer\nt1,w1,p1,Hello world\n"
    content_b = b"task_id,worker_id,prompt,answer\nt1,w1,p1,Hello world\n"
    content_c = b"task_id,worker_id,prompt,answer\nt1,w1,p1,Hello world!\n"

    hash_a = compute_content_sha256(content_a)
    hash_b = compute_content_sha256(content_b)
    hash_c = compute_content_sha256(content_c)

    assert len(hash_a) == 64
    assert hash_a == hash_b
    assert hash_a != hash_c


def test_canonical_sha256_deterministic_ordering():
    # Rows in different order
    records_1 = [
        {"task_id": "T2", "worker_id": "W2", "prompt": "P2", "answer": "Answer 2"},
        {"task_id": "T1", "worker_id": "W1", "prompt": "P1", "answer": "Answer 1"},
    ]
    records_2 = [
        {"task_id": "T1", "worker_id": "W1", "prompt": "P1", "answer": "Answer 1"},
        {"task_id": "T2", "worker_id": "W2", "prompt": "P2", "answer": "Answer 2"},
    ]

    hash_1, schema_1 = compute_canonical_sha256(records_1)
    hash_2, schema_2 = compute_canonical_sha256(records_2)

    assert hash_1 == hash_2
    assert schema_1 == schema_2


def test_canonical_sha256_whitespace_and_unicode_normalization():
    # Record with trailing whitespace and different Unicode normalization forms (NFC vs NFD)
    # e.g. café with composed é (NFC) vs decomposed e + acute (NFD)
    composed = "café"
    decomposed = unicodedata.normalize("NFD", composed)

    records_nfc = [{"task_id": "T1", "worker_id": "W1", "prompt": "Question  ", "answer": composed}]
    records_nfd = [
        {"task_id": "T1", "worker_id": "W1", "prompt": "Question", "answer": decomposed + "  "}
    ]

    hash_nfc, _ = compute_canonical_sha256(records_nfc)
    hash_nfd, _ = compute_canonical_sha256(records_nfd)

    assert hash_nfc == hash_nfd


def test_canonical_sha256_detects_semantic_differences():
    records_base = [
        {"task_id": "T1", "worker_id": "W1", "prompt": "P1", "answer": "Authentic worker text"}
    ]
    records_altered = [
        {"task_id": "T1", "worker_id": "W1", "prompt": "P1", "answer": "Altered worker text"}
    ]

    hash_base, _ = compute_canonical_sha256(records_base)
    hash_altered, _ = compute_canonical_sha256(records_altered)

    assert hash_base != hash_altered


def test_empty_records_canonicalization():
    hash_empty, schema_empty = compute_canonical_sha256([])
    assert len(hash_empty) == 64
    assert len(schema_empty) == 64


def test_canonical_sha256_header_ordering_invariance():
    # Headers in different key order inside each row dictionary
    records_a = [
        {"task_id": "T1", "worker_id": "W1", "prompt": "P1", "answer": "A1"},
        {"task_id": "T2", "worker_id": "W2", "prompt": "P2", "answer": "A2"},
    ]
    records_b = [
        {"answer": "A1", "prompt": "P1", "worker_id": "W1", "task_id": "T1"},
        {"worker_id": "W2", "task_id": "T2", "answer": "A2", "prompt": "P2"},
    ]
    hash_a, schema_a = compute_canonical_sha256(records_a)
    hash_b, schema_b = compute_canonical_sha256(records_b)

    assert hash_a == hash_b
    assert schema_a == schema_b


def test_canonical_sha256_utf8_bom_removal():
    # Record with UTF-8 BOM prefix in column header and value
    records_clean = [{"task_id": "T1", "worker_id": "W1", "prompt": "P1", "answer": "Hello world"}]
    records_bom = [
        {
            "\ufefftask_id": "T1",
            "worker_id": "\ufeffW1",
            "prompt": "P1",
            "answer": "\ufeffHello world",
        }
    ]

    hash_clean, schema_clean = compute_canonical_sha256(records_clean)
    hash_bom, schema_bom = compute_canonical_sha256(records_bom)

    assert hash_clean == hash_bom
    assert schema_clean == schema_bom


def test_canonical_sha256_missing_and_null_fields():
    # Records with None or missing optional fields
    records_a = [{"task_id": "T1", "worker_id": None, "answer": "Only answer"}]
    records_b = [{"task_id": "T1", "answer": "Only answer"}]

    hash_a, _ = compute_canonical_sha256(records_a)
    hash_b, _ = compute_canonical_sha256(records_b)

    assert len(hash_a) == 64
    assert len(hash_b) == 64
    # Difference in explicit key presence vs missing is reflected in schema fingerprint
    _, schema_a = compute_canonical_sha256(records_a)
    _, schema_b = compute_canonical_sha256(records_b)
    assert schema_a != schema_b


def test_canonical_sha256_mixed_types_and_numbers():
    records_numeric = [
        {"task_id": 101, "worker_id": "W1", "score": 42.5, "flagged": False, "answer": "Ans"}
    ]
    hash_num, _ = compute_canonical_sha256(records_numeric)
    assert len(hash_num) == 64


def test_canonical_sha256_duplicate_rows():
    # Deterministic handling of duplicate rows
    records = [
        {"task_id": "T1", "worker_id": "W1", "answer": "Same"},
        {"task_id": "T1", "worker_id": "W1", "answer": "Same"},
    ]
    h1, s1 = compute_canonical_sha256(records)
    h2, s2 = compute_canonical_sha256(records[::-1])
    assert h1 == h2
    assert s1 == s2
