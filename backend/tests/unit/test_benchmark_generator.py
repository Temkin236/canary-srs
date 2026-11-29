from app.schemas.benchmark import SyntheticGenerateRequest
from app.services.benchmark_generator import (
    SyntheticBenchmarkGenerator,
)


class TestSyntheticBenchmarkGenerator:
    def test_deterministic_reproducibility(self):
        """Same seed and parameters produce identical records and identical content hash."""
        req_1 = SyntheticGenerateRequest(
            random_seed=42,
            total_samples=50,
            clean_ratio=0.5,
        )
        gen_1 = SyntheticBenchmarkGenerator(req_1)
        records_1, cat_1, gt_1, hash_1 = gen_1.generate()

        req_2 = SyntheticGenerateRequest(
            random_seed=42,
            total_samples=50,
            clean_ratio=0.5,
        )
        gen_2 = SyntheticBenchmarkGenerator(req_2)
        records_2, cat_2, gt_2, hash_2 = gen_2.generate()

        assert hash_1 == hash_2
        assert len(records_1) == 50
        assert len(records_2) == 50
        assert [r["id"] for r in records_1] == [r["id"] for r in records_2]
        assert [r["answer"] for r in records_1] == [r["answer"] for r in records_2]
        assert cat_1 == cat_2
        assert gt_1 == gt_2

    def test_different_seeds_produce_distinct_datasets(self):
        """Different seeds produce different randomized variants and distinct hashes."""
        req_a = SyntheticGenerateRequest(random_seed=101, total_samples=40)
        req_b = SyntheticGenerateRequest(random_seed=202, total_samples=40)

        _, _, _, hash_a = SyntheticBenchmarkGenerator(req_a).generate()
        _, _, _, hash_b = SyntheticBenchmarkGenerator(req_b).generate()

        assert hash_a != hash_b

    def test_category_distribution_and_shared_domain_negatives(self):
        """Verifies inclusion of critical shared domain terminology negative controls."""
        req = SyntheticGenerateRequest(
            random_seed=77,
            total_samples=60,
            clean_ratio=0.5,
            include_shared_domain_negatives=True,
            include_typo_markers=True,
            include_near_duplicates=True,
            include_velocity_anomalies=True,
        )
        records, cat_counts, gt_counts, _ = SyntheticBenchmarkGenerator(req).generate()

        assert len(records) == 60
        # Positive and clean counts match target
        assert gt_counts["clean"] == 30
        assert sum(v for k, v in gt_counts.items() if k != "clean") == 30

        # Verify shared domain negatives are included and labeled as clean (is_contaminated=False)
        assert "shared_domain_negative" in cat_counts
        shared_domain_recs = [
            r for r in records if r["scenario_category"] == "shared_domain_negative"
        ]
        assert len(shared_domain_recs) > 0
        for r in shared_domain_recs:
            assert r["is_contaminated"] is False
            assert r["ground_truth_label"] == "clean"
            # Ensure reference answers exist for domain similarity testing
            assert len(r["reference_answers"]) > 0

        # Verify marker contamination records
        marker_recs = [r for r in records if r["ground_truth_label"] == "marker_contamination"]
        assert len(marker_recs) > 0
        for r in marker_recs:
            assert r["is_contaminated"] is True
            assert r["expected_marker"] is not None

        # Verify duplicate records
        dup_recs = [r for r in records if r["ground_truth_label"] == "duplicate_contamination"]
        assert len(dup_recs) > 0
        for r in dup_recs:
            assert r["is_contaminated"] is True

        # Verify velocity anomaly records
        velocity_recs = [r for r in records if r["ground_truth_label"] == "velocity_anomaly"]
        assert len(velocity_recs) > 0
        for r in velocity_recs:
            assert r["is_contaminated"] is True
            assert r["seconds_spent"] is not None and r["seconds_spent"] < 5.0

    def test_missing_timestamps_scenario(self):
        """Verifies that records without timestamps are generated for testing denominators."""
        req = SyntheticGenerateRequest(
            random_seed=99,
            total_samples=70,
            include_missing_timestamps=True,
        )
        records, _, _, _ = SyntheticBenchmarkGenerator(req).generate()

        missing_timing = [r for r in records if r.get("seconds_spent") is None]
        assert len(missing_timing) > 0
        for r in missing_timing:
            assert "speed" not in r["applicable_checks"]
