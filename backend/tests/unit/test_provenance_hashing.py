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
