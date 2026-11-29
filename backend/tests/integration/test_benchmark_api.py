import io


def test_benchmark_suite_lifecycle(client):
    # 1. Create suite
    create_res = client.post(
        "/api/v1/benchmarks",
        json={
            "name": "Test Engineering Suite",
            "description": "Verification suite for Milestone 4.",
        },
    )
    assert create_res.status_code == 201
    suite_data = create_res.json()
    suite_id = suite_data["id"]
    assert suite_data["name"] == "Test Engineering Suite"
    assert suite_data["dataset_count"] == 0

    # 2. List suites
    list_res = client.get("/api/v1/benchmarks")
    assert list_res.status_code == 200
    suites = list_res.json()
    assert any(s["id"] == suite_id for s in suites)

    # 3. Get suite detail
    detail_res = client.get(f"/api/v1/benchmarks/{suite_id}")
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert detail["suite"]["name"] == "Test Engineering Suite"
    assert len(detail["datasets"]) == 0

    # 4. Delete suite
    del_res = client.delete(f"/api/v1/benchmarks/{suite_id}")
    assert del_res.status_code == 204

    # 5. Confirm 404
    get_res = client.get(f"/api/v1/benchmarks/{suite_id}")
    assert get_res.status_code == 404


def test_synthetic_generation_and_run_evaluation(client):
    # 1. Create suite
    suite_res = client.post(
        "/api/v1/benchmarks",
        json={"name": "Synthetic Eval Suite", "description": "Suite with generated benchmark."},
    )
    suite_id = suite_res.json()["id"]

    # 2. Generate synthetic dataset and save to suite
    gen_res = client.post(
        "/api/v1/benchmarks/generate",
        json={
            "suite_id": suite_id,
            "dataset_name": "Synthetic Quality Set v1",
            "version": "v1.0",
            "random_seed": 42,
            "total_samples": 40,
            "clean_ratio": 0.5,
            "save_to_suite": True,
        },
    )
    assert gen_res.status_code == 200
    gen_data = gen_res.json()
    dataset_id = gen_data["dataset_id"]
    assert dataset_id is not None
    assert gen_data["sample_size"] == 40
    assert len(gen_data["preview_samples"]) > 0

    # 3. Retrieve dataset preview
    ds_res = client.get(f"/api/v1/benchmarks/{suite_id}/datasets/{dataset_id}")
    assert ds_res.status_code == 200
    ds_data = ds_res.json()
    assert len(ds_data["preview_records"]) == 40

    # 4. Execute Benchmark Run
    run_res = client.post(
        f"/api/v1/benchmarks/{suite_id}/runs",
        json={
            "dataset_id": dataset_id,
            "name": "Initial Baseline Run",
            "threshold_config": {
                "evidence_threshold": "Medium",
                "near_dup_threshold": 0.80,
                "speed_velocity_threshold": 15.0,
            },
        },
    )
    assert run_res.status_code == 201
    run_data = run_res.json()
    run_id = run_data["id"]
    assert run_data["status"] == "completed"

    summary = run_data["summary_metrics"]
    matrix = summary["confusion_matrix"]
    assert matrix["total_samples"] == 40
    assert matrix["true_positives"] + matrix["false_negatives"] == 20  # 20 positives
    assert matrix["true_negatives"] + matrix["false_positives"] == 20  # 20 negatives

    # Check metrics with Wilson intervals
    tpr = summary["tpr"]
    fpr = summary["fpr"]
    f1 = summary["f1"]
    assert tpr["value"] is not None
    assert tpr["ci_lower"] is not None
    assert tpr["ci_upper"] is not None
    assert fpr["value"] is not None
    assert f1["value"] is not None

    # Check per-detector breakdown
    per_det = run_data["per_detector_metrics"]
    assert "marker" in per_det
    assert "similarity" in per_det
    assert "duplicates" in per_det
    assert "speed" in per_det
    assert per_det["marker"]["applicable_samples"] > 0
    assert per_det["duplicates"]["applicable_samples"] > 0

    # 5. Get run details endpoint
    get_run_res = client.get(f"/api/v1/benchmarks/runs/{run_id}")
    assert get_run_res.status_code == 200
    assert get_run_res.json()["id"] == run_id

    # 6. Run interactive threshold calibration
    calib_res = client.post(f"/api/v1/benchmarks/runs/{run_id}/calibrate")
    assert calib_res.status_code == 200
    calib_data = calib_res.json()
    assert len(calib_data["threshold_table"]) == 3  # High, Medium, Low
    assert len(calib_data["roc_points"]) == 3
    assert len(calib_data["pr_points"]) == 3
    assert calib_data["advisory_recommendation"] is not None

    # 7. Export Run as JSON and CSV
    export_json = client.get(f"/api/v1/benchmarks/runs/{run_id}/export?format=json")
    assert export_json.status_code == 200
    assert "summary_metrics" in export_json.json()

    export_csv = client.get(f"/api/v1/benchmarks/runs/{run_id}/export?format=csv")
    assert export_csv.status_code == 200
    assert "Metric,Value,Numerator,Denominator" in export_csv.text


def test_custom_dataset_upload_and_comparison(client):
    # 1. Create suite
    suite_res = client.post(
        "/api/v1/benchmarks",
        json={"name": "Comparison Suite"},
    )
    suite_id = suite_res.json()["id"]

    # 2. Upload valid CSV dataset
    csv_content = (
        "task_id,worker_id,prompt,answer,is_contaminated,ground_truth_label,seconds_spent\n"
        "t1,w1,Explain tides,Lunar gravity causes tides,false,clean,40.0\n"
        "t1,w2,Explain tides,Lunar gravity causes tides,false,clean,42.0\n"
        "t1,w3,Explain tides,Lunar cnry_leak tides,true,marker_contamination,20.0\n"
        "t1,w4,Explain tides,Lunar cnry_leak tides,true,marker_contamination,1.0\n"
    )
    files = {"file": ("custom_benchmark.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")}
    upload_res = client.post(f"/api/v1/benchmarks/{suite_id}/datasets/upload", files=files)
    assert upload_res.status_code == 201
    dataset_id = upload_res.json()["id"]

    # 3. Execute Run A with Medium threshold
    run_a_res = client.post(
        f"/api/v1/benchmarks/{suite_id}/runs",
        json={
            "dataset_id": dataset_id,
            "name": "Run Medium",
            "threshold_config": {"evidence_threshold": "Medium"},
        },
    )
    run_a_id = run_a_res.json()["id"]

    # 4. Execute Run B with Low threshold
    run_b_res = client.post(
        f"/api/v1/benchmarks/{suite_id}/runs",
        json={
            "dataset_id": dataset_id,
            "name": "Run Low",
            "threshold_config": {"evidence_threshold": "Low"},
        },
    )
    run_b_id = run_b_res.json()["id"]

    # 5. Compare runs side-by-side
    comp_res = client.get(
        f"/api/v1/benchmarks/runs/compare?run_id_a={run_a_id}&run_id_b={run_b_id}"
    )
    assert comp_res.status_code == 200
    comp_data = comp_res.json()
    assert comp_data["is_same_dataset"] is True
    assert comp_data["is_statistically_comparable"] is True
    assert "metric_differences" in comp_data


def test_seed_default_suite_endpoint(client):
    seed_res = client.post("/api/v1/benchmarks/seed-default")
    assert seed_res.status_code == 200
    data = seed_res.json()
    assert data["status"] in ("created", "exists")
    assert "suite_id" in data

    # Re-calling is idempotent
    second_res = client.post("/api/v1/benchmarks/seed-default")
    assert second_res.status_code == 200
    assert second_res.json()["status"] == "exists"
