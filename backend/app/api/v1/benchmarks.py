import csv
import io
import json
import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Header, HTTPException, Query, UploadFile, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import get_optional_current_user
from app.db.session import get_db
from app.models.benchmark import BenchmarkDataset, BenchmarkRun, BenchmarkSuite
from app.models.user import User
from app.schemas.benchmark import (
    BenchmarkDatasetResponse,
    BenchmarkRecordSchema,
    BenchmarkRunComparisonResponse,
    BenchmarkRunCreate,
    BenchmarkRunResponse,
    BenchmarkSuiteCreate,
    BenchmarkSuiteResponse,
    CalibrationResultsSchema,
    SyntheticGenerateRequest,
    SyntheticGenerateResponse,
    ThresholdConfigSchema,
)
from app.services.benchmark_evaluator import BenchmarkEvaluator
from app.services.benchmark_generator import SyntheticBenchmarkGenerator, compute_dataset_hash
from app.services.benchmark_validator import (
    export_benchmark_dataset_csv,
    export_benchmark_dataset_jsonl,
    parse_benchmark_file_content,
)
from app.services.isolation import get_user_membership, verify_benchmark_suite_access
from app.services.rbac import Permission, has_permission

router = APIRouter(prefix="/benchmarks", tags=["Benchmark Laboratory & Calibration"])


def _get_authorized_suite(
    suite_id: str,
    user: Optional[User],
    organization_id: Optional[str],
    permission: Permission,
    db: Session,
) -> BenchmarkSuite:
    suite = db.query(BenchmarkSuite).filter(BenchmarkSuite.id == suite_id).first()
    if not suite:
        raise HTTPException(status_code=404, detail="Benchmark suite not found.")
    verify_benchmark_suite_access(
        suite=suite,
        user=user,
        organization_id=organization_id,
        db=db,
        required_permission=permission,
    )
    return suite


def _get_authorized_dataset(
    suite_id: str,
    dataset_id: str,
    user: Optional[User],
    organization_id: Optional[str],
    permission: Permission,
    db: Session,
) -> BenchmarkDataset:
    suite = _get_authorized_suite(suite_id, user, organization_id, permission, db)
    dataset = (
        db.query(BenchmarkDataset)
        .filter(BenchmarkDataset.id == dataset_id, BenchmarkDataset.suite_id == suite.id)
        .first()
    )
    if not dataset:
        raise HTTPException(status_code=404, detail="Benchmark dataset not found.")
    return dataset


def _get_authorized_run(
    run_id: str,
    user: Optional[User],
    organization_id: Optional[str],
    permission: Permission,
    db: Session,
) -> BenchmarkRun:
    run = db.query(BenchmarkRun).filter(BenchmarkRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Benchmark run not found.")
    if run.suite:
        verify_benchmark_suite_access(
            suite=run.suite,
            user=user,
            organization_id=organization_id,
            db=db,
            required_permission=permission,
        )
    return run


# ============================================================================
# 1. Benchmark Suites Management
# ============================================================================


@router.get("", response_model=List[BenchmarkSuiteResponse])
def list_benchmark_suites(
    organization_id: Optional[str] = Query(None),
    x_organization_id: Optional[str] = Header(None, alias="X-Organization-Id"),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    """
    Lists benchmark suites with summarized dataset and run counts.
    Supports organization-scoped filtering.
    """
    target_org = organization_id or x_organization_id
    query = db.query(BenchmarkSuite)
    if target_org:
        if not current_user:
            raise HTTPException(status_code=401, detail="Authentication required")
        membership = get_user_membership(target_org, current_user, db)
        if not membership:
            raise HTTPException(status_code=404, detail="Organization not found")
        if not has_permission(membership.role, Permission.BENCHMARK_READ):
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        query = query.filter(BenchmarkSuite.organization_id == target_org)

    suites = query.order_by(BenchmarkSuite.created_at.desc()).all()
    results = []
    for s in suites:
        latest_run = None
        if s.runs:
            lr = s.runs[0]
            latest_run = {
                "id": lr.id,
                "name": lr.name,
                "status": lr.status,
                "engine_version": lr.engine_version,
                "created_at": lr.created_at.isoformat(),
                "f1": lr.summary_metrics.get("f1", {}).get("value") if lr.summary_metrics else None,
                "tpr": lr.summary_metrics.get("tpr", {}).get("value")
                if lr.summary_metrics
                else None,
                "fpr": lr.summary_metrics.get("fpr", {}).get("value")
                if lr.summary_metrics
                else None,
            }
        results.append(
            BenchmarkSuiteResponse(
                id=s.id,
                name=s.name,
                description=s.description,
                created_at=s.created_at,
                dataset_count=len(s.datasets),
                run_count=len(s.runs),
                latest_run=latest_run,
            )
        )
    return results


@router.post("", response_model=BenchmarkSuiteResponse, status_code=status.HTTP_201_CREATED)
def create_benchmark_suite(
    payload: BenchmarkSuiteCreate,
    organization_id: Optional[str] = Query(None),
    x_organization_id: Optional[str] = Header(None, alias="X-Organization-Id"),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    """Creates a new named benchmark suite within an organization if provided."""
    target_org = organization_id or x_organization_id
    if target_org:
        if not current_user:
            raise HTTPException(status_code=401, detail="Authentication required")
        membership = get_user_membership(target_org, current_user, db)
        if not membership:
            raise HTTPException(status_code=404, detail="Organization not found")
        if not has_permission(membership.role, Permission.BENCHMARK_CREATE):
            raise HTTPException(status_code=403, detail="Insufficient permissions")

    suite = BenchmarkSuite(
        id=str(uuid.uuid4()),
        organization_id=target_org if target_org else None,
        name=payload.name.strip(),
        description=payload.description.strip() if payload.description else None,
    )
    db.add(suite)
    db.commit()
    db.refresh(suite)
    return BenchmarkSuiteResponse(
        id=suite.id,
        name=suite.name,
        description=suite.description,
        created_at=suite.created_at,
        dataset_count=0,
        run_count=0,
    )


@router.get("/{suite_id}", response_model=Dict[str, Any])
def get_benchmark_suite(
    suite_id: str,
    x_organization_id: Optional[str] = Header(None, alias="X-Organization-Id"),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    """Retrieves benchmark suite details including its datasets and evaluation runs."""
    suite = _get_authorized_suite(
        suite_id=suite_id,
        user=current_user,
        organization_id=x_organization_id,
        permission=Permission.BENCHMARK_READ,
        db=db,
    )

    datasets = [
        BenchmarkDatasetResponse(
            id=d.id,
            suite_id=d.suite_id,
            name=d.name,
            version=d.version,
            source_type=d.source_type,
            content_hash=d.content_hash,
            sample_size=d.sample_size,
            category_distribution=d.category_distribution,
            generator_config=d.generator_config,
            created_at=d.created_at,
        )
        for d in suite.datasets
    ]

    runs = [
        {
            "id": r.id,
            "name": r.name,
            "dataset_id": r.dataset_id,
            "engine_version": r.engine_version,
            "status": r.status,
            "threshold_config": r.threshold_config,
            "summary_metrics": r.summary_metrics,
            "execution_time_ms": r.execution_time_ms,
            "created_at": r.created_at.isoformat(),
            "completed_at": r.completed_at.isoformat() if r.completed_at else None,
        }
        for r in suite.runs
    ]

    return {
        "suite": {
            "id": suite.id,
            "name": suite.name,
            "description": suite.description,
            "created_at": suite.created_at.isoformat(),
        },
        "datasets": datasets,
        "runs": runs,
    }


@router.delete("/{suite_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_benchmark_suite(
    suite_id: str,
    x_organization_id: Optional[str] = Header(None, alias="X-Organization-Id"),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    """Cascading deletion of a benchmark suite and all attached datasets/runs."""
    suite = _get_authorized_suite(
        suite_id=suite_id,
        user=current_user,
        organization_id=x_organization_id,
        permission=Permission.BENCHMARK_DELETE,
        db=db,
    )
    db.delete(suite)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ============================================================================
# 2. Synthetic Generation & Dataset Upload
# ============================================================================


@router.post("/generate", response_model=SyntheticGenerateResponse)
def generate_synthetic_benchmark(
    payload: SyntheticGenerateRequest,
    x_organization_id: Optional[str] = Header(None, alias="X-Organization-Id"),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    """
    Generates a deterministic synthetic benchmark dataset (Phase 3).
    Optionally attaches and saves the dataset to an authorized benchmark suite.
    """
    generator = SyntheticBenchmarkGenerator(payload)
    records, cat_counts, gt_counts, content_hash = generator.generate()

    dataset_id = None
    if payload.save_to_suite:
        suite = None
        if payload.suite_id:
            suite = _get_authorized_suite(
                suite_id=payload.suite_id,
                user=current_user,
                organization_id=x_organization_id,
                permission=Permission.BENCHMARK_CREATE,
                db=db,
            )

        if not suite:
            # Auto-create or use default suite
            suite = (
                db.query(BenchmarkSuite)
                .filter(BenchmarkSuite.name == "Canary Standard Suite")
                .first()
            )
            if not suite:
                suite = BenchmarkSuite(
                    id=str(uuid.uuid4()),
                    name="Canary Standard Suite",
                    description="Standard benchmark suite for detector accuracy and calibration.",
                )
                db.add(suite)
                db.flush()

        dataset_id = str(uuid.uuid4())
        dataset = BenchmarkDataset(
            id=dataset_id,
            suite_id=suite.id,
            name=payload.dataset_name,
            version=payload.version,
            source_type="synthetic",
            content_hash=content_hash,
            sample_size=len(records),
            category_distribution=cat_counts,
            records_json=records,
            generator_config=payload.model_dump(),
        )
        db.add(dataset)
        db.commit()

    preview = [BenchmarkRecordSchema(**r) for r in records[:10]]

    return SyntheticGenerateResponse(
        dataset_id=dataset_id,
        name=payload.dataset_name,
        version=payload.version,
        random_seed=payload.random_seed,
        sample_size=len(records),
        content_hash=content_hash,
        category_distribution=cat_counts,
        ground_truth_distribution=gt_counts,
        preview_samples=preview,
    )


@router.post(
    "/{suite_id}/datasets/upload",
    response_model=BenchmarkDatasetResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_custom_benchmark_dataset(
    suite_id: str,
    file: UploadFile = File(...),
    dataset_name: Optional[str] = Query(None),
    version: str = Query("v1.0"),
    x_organization_id: Optional[str] = Header(None, alias="X-Organization-Id"),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    """
    Uploads and validates a custom labeled benchmark dataset in CSV or JSONL format.
    Enforces tenant isolation on suite.
    """
    suite = _get_authorized_suite(
        suite_id=suite_id,
        user=current_user,
        organization_id=x_organization_id,
        permission=Permission.BENCHMARK_CREATE,
        db=db,
    )

    content = await file.read()
    if len(content) > 10 * 1024 * 1024:  # 10 MB limit
        raise HTTPException(status_code=413, detail="Benchmark dataset exceeds 10 MB limit.")

    filename = file.filename or "dataset.csv"
    records, errors = parse_benchmark_file_content(content, filename)
    if errors:
        raise HTTPException(
            status_code=422,
            detail={"message": "Benchmark dataset validation failed.", "errors": errors[:25]},
        )

    cat_counts: Dict[str, int] = {}
    for r in records:
        cat = r.get("scenario_category", r.get("ground_truth_label", "clean"))
        cat_counts[cat] = cat_counts.get(cat, 0) + 1

    content_hash = compute_dataset_hash(records)
    dataset = BenchmarkDataset(
        id=str(uuid.uuid4()),
        suite_id=suite.id,
        name=dataset_name or filename,
        version=version,
        source_type="custom_upload",
        content_hash=content_hash,
        sample_size=len(records),
        category_distribution=cat_counts,
        records_json=records,
        generator_config={"filename": filename, "uploaded_bytes": len(content)},
    )
    db.add(dataset)
    db.commit()
    db.refresh(dataset)

    return BenchmarkDatasetResponse(
        id=dataset.id,
        suite_id=dataset.suite_id,
        name=dataset.name,
        version=dataset.version,
        source_type=dataset.source_type,
        content_hash=dataset.content_hash,
        sample_size=dataset.sample_size,
        category_distribution=dataset.category_distribution,
        generator_config=dataset.generator_config,
        created_at=dataset.created_at,
    )


@router.get("/{suite_id}/datasets/{dataset_id}")
def get_benchmark_dataset(
    suite_id: str,
    dataset_id: str,
    limit: int = Query(50, ge=1, le=500),
    x_organization_id: Optional[str] = Header(None, alias="X-Organization-Id"),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    """Retrieves benchmark dataset metadata and record previews with tenant verification."""
    dataset = _get_authorized_dataset(
        suite_id=suite_id,
        dataset_id=dataset_id,
        user=current_user,
        organization_id=x_organization_id,
        permission=Permission.BENCHMARK_READ,
        db=db,
    )

    records = dataset.records_json or []
    return {
        "id": dataset.id,
        "suite_id": dataset.suite_id,
        "name": dataset.name,
        "version": dataset.version,
        "source_type": dataset.source_type,
        "content_hash": dataset.content_hash,
        "sample_size": dataset.sample_size,
        "category_distribution": dataset.category_distribution,
        "created_at": dataset.created_at.isoformat(),
        "preview_records": records[:limit],
    }


@router.get("/{suite_id}/datasets/{dataset_id}/export")
def export_benchmark_dataset(
    suite_id: str,
    dataset_id: str,
    format: str = Query("csv", pattern="^(csv|jsonl)$"),
    x_organization_id: Optional[str] = Header(None, alias="X-Organization-Id"),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    """Exports benchmark dataset as sanitized CSV or JSONL (Phase 11 Formula Injection defense)."""
    dataset = _get_authorized_dataset(
        suite_id=suite_id,
        dataset_id=dataset_id,
        user=current_user,
        organization_id=x_organization_id,
        permission=Permission.BENCHMARK_READ,
        db=db,
    )

    records = dataset.records_json or []
    if format == "csv":
        csv_data = export_benchmark_dataset_csv(records)
        return Response(
            content=csv_data,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{dataset.name}.csv"'},
        )
    else:
        jsonl_data = export_benchmark_dataset_jsonl(records)
        return Response(
            content=jsonl_data,
            media_type="application/x-ndjson",
            headers={"Content-Disposition": f'attachment; filename="{dataset.name}.jsonl"'},
        )


# ============================================================================
# 3. Benchmark Runs & Evaluation
# ============================================================================


@router.post(
    "/{suite_id}/runs", response_model=BenchmarkRunResponse, status_code=status.HTTP_201_CREATED
)
def execute_benchmark_run(
    suite_id: str,
    payload: BenchmarkRunCreate,
    x_organization_id: Optional[str] = Header(None, alias="X-Organization-Id"),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    """
    Executes a reproducible evaluation run on a benchmark dataset (Phases 5, 6, 7).
    Guarantees strict ground-truth isolation while measuring empirical detection performance.
    """
    suite = _get_authorized_suite(
        suite_id=suite_id,
        user=current_user,
        organization_id=x_organization_id,
        permission=Permission.BENCHMARK_CREATE,
        db=db,
    )

    dataset = (
        db.query(BenchmarkDataset)
        .filter(BenchmarkDataset.id == payload.dataset_id, BenchmarkDataset.suite_id == suite.id)
        .first()
    )
    if not dataset:
        raise HTTPException(status_code=404, detail="Benchmark dataset not found in this suite.")

    records = dataset.records_json or []
    if not records:
        raise HTTPException(status_code=400, detail="Cannot evaluate an empty benchmark dataset.")

    config = payload.threshold_config or ThresholdConfigSchema()

    evaluator = BenchmarkEvaluator(records, config)
    results = evaluator.evaluate()

    run_id = str(uuid.uuid4())
    run_name = payload.name or f"Evaluation Run {dataset.name} ({config.evidence_threshold})"

    run = BenchmarkRun(
        id=run_id,
        suite_id=suite.id,
        dataset_id=dataset.id,
        name=run_name,
        engine_version="0.2.0",
        status="completed",
        threshold_config=config.model_dump(),
        summary_metrics=results["summary_metrics"].model_dump(),
        per_detector_metrics={
            k: v.model_dump() for k, v in results["per_detector_metrics"].items()
        },
        failure_samples=[f.model_dump() for f in results["failure_samples"]],
        calibration_results=results["calibration_results"].model_dump(),
        execution_time_ms=results["execution_time_ms"],
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    return BenchmarkRunResponse(
        id=run.id,
        suite_id=run.suite_id,
        dataset_id=run.dataset_id,
        name=run.name,
        engine_version=run.engine_version,
        status=run.status,
        threshold_config=run.threshold_config,
        summary_metrics=run.summary_metrics,
        per_detector_metrics=run.per_detector_metrics,
        failure_samples=run.failure_samples,
        calibration_results=run.calibration_results,
        execution_time_ms=run.execution_time_ms,
        created_at=run.created_at,
        completed_at=run.completed_at,
    )


@router.get("/runs/compare", response_model=BenchmarkRunComparisonResponse)
def compare_benchmark_runs(
    run_id_a: str = Query(..., description="First run ID"),
    run_id_b: str = Query(..., description="Second run ID"),
    x_organization_id: Optional[str] = Header(None, alias="X-Organization-Id"),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    """
    Direct side-by-side comparison between two benchmark runs (Phase 10).
    Verifies dataset equality and highlights differences in TPR, FPR, F1, and detector performance.
    """
    run_a = _get_authorized_run(
        run_id=run_id_a,
        user=current_user,
        organization_id=x_organization_id,
        permission=Permission.BENCHMARK_READ,
        db=db,
    )
    run_b = _get_authorized_run(
        run_id=run_id_b,
        user=current_user,
        organization_id=x_organization_id,
        permission=Permission.BENCHMARK_READ,
        db=db,
    )

    is_same_dataset = run_a.dataset_id == run_b.dataset_id
    notes = []

    if is_same_dataset:
        notes.append("Runs were evaluated against the exact same dataset version.")
        is_statistically_comparable = True
    else:
        notes.append(
            "WARNING: Runs were evaluated on different datasets. "
            "Direct statistical comparison may be confounded."
        )
        is_statistically_comparable = False

    # Compute metric deltas (Run B - Run A)
    deltas: Dict[str, Dict[str, Any]] = {}
    metrics_a = run_a.summary_metrics or {}
    metrics_b = run_b.summary_metrics or {}

    for metric_key in ["accuracy", "precision", "recall", "specificity", "f1", "tpr", "fpr"]:
        val_a = metrics_a.get(metric_key, {}).get("value")
        val_b = metrics_b.get(metric_key, {}).get("value")
        diff = (val_b - val_a) if (val_a is not None and val_b is not None) else None
        deltas[metric_key] = {
            "run_a_value": val_a,
            "run_b_value": val_b,
            "delta": round(diff, 4) if diff is not None else None,
        }

    return BenchmarkRunComparisonResponse(
        run_a=BenchmarkRunResponse(
            id=run_a.id,
            suite_id=run_a.suite_id,
            dataset_id=run_a.dataset_id,
            name=run_a.name,
            engine_version=run_a.engine_version,
            status=run_a.status,
            threshold_config=run_a.threshold_config,
            summary_metrics=run_a.summary_metrics,
            per_detector_metrics=run_a.per_detector_metrics,
            failure_samples=run_a.failure_samples,
            calibration_results=run_a.calibration_results,
            execution_time_ms=run_a.execution_time_ms,
            created_at=run_a.created_at,
            completed_at=run_a.completed_at,
        ),
        run_b=BenchmarkRunResponse(
            id=run_b.id,
            suite_id=run_b.suite_id,
            dataset_id=run_b.dataset_id,
            name=run_b.name,
            engine_version=run_b.engine_version,
            status=run_b.status,
            threshold_config=run_b.threshold_config,
            summary_metrics=run_b.summary_metrics,
            per_detector_metrics=run_b.per_detector_metrics,
            failure_samples=run_b.failure_samples,
            calibration_results=run_b.calibration_results,
            execution_time_ms=run_b.execution_time_ms,
            created_at=run_b.created_at,
            completed_at=run_b.completed_at,
        ),
        is_same_dataset=is_same_dataset,
        is_statistically_comparable=is_statistically_comparable,
        comparison_notes=notes,
        metric_differences=deltas,
    )


@router.get("/runs/{run_id}", response_model=BenchmarkRunResponse)
def get_benchmark_run(
    run_id: str,
    x_organization_id: Optional[str] = Header(None, alias="X-Organization-Id"),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    """Retrieves full details, confusion matrix, and Wilson CIs for a benchmark run."""
    run = _get_authorized_run(
        run_id=run_id,
        user=current_user,
        organization_id=x_organization_id,
        permission=Permission.BENCHMARK_READ,
        db=db,
    )

    return BenchmarkRunResponse(
        id=run.id,
        suite_id=run.suite_id,
        dataset_id=run.dataset_id,
        name=run.name,
        engine_version=run.engine_version,
        status=run.status,
        threshold_config=run.threshold_config,
        summary_metrics=run.summary_metrics,
        per_detector_metrics=run.per_detector_metrics,
        failure_samples=run.failure_samples,
        calibration_results=run.calibration_results,
        execution_time_ms=run.execution_time_ms,
        created_at=run.created_at,
        completed_at=run.completed_at,
        error_message=run.error_message,
    )


@router.post("/runs/{run_id}/calibrate", response_model=CalibrationResultsSchema)
def run_threshold_calibration(
    run_id: str,
    x_organization_id: Optional[str] = Header(None, alias="X-Organization-Id"),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    """
    Runs interactive threshold calibration sweep on the run's dataset (Phase 7).
    Returns ROC operating points, PR curve points, and advisory recommendations.
    """
    run = _get_authorized_run(
        run_id=run_id,
        user=current_user,
        organization_id=x_organization_id,
        permission=Permission.BENCHMARK_CREATE,
        db=db,
    )

    dataset = db.query(BenchmarkDataset).filter(BenchmarkDataset.id == run.dataset_id).first()
    if not dataset or not dataset.records_json:
        raise HTTPException(status_code=400, detail="Run dataset records not available.")

    evaluator = BenchmarkEvaluator(dataset.records_json)
    results = evaluator.evaluate()
    calib = results["calibration_results"]

    # Update run calibration results
    run.calibration_results = calib.model_dump()
    db.commit()

    return calib


@router.get("/runs/{run_id}/export")
def export_benchmark_run_results(
    run_id: str,
    format: str = Query("json", pattern="^(json|csv)$"),
    x_organization_id: Optional[str] = Header(None, alias="X-Organization-Id"),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    """Exports benchmark run metrics as JSON or CSV with formula-injection defenses."""
    run = _get_authorized_run(
        run_id=run_id,
        user=current_user,
        organization_id=x_organization_id,
        permission=Permission.BENCHMARK_READ,
        db=db,
    )

    if format == "json":
        payload = {
            "run_id": run.id,
            "suite_id": run.suite_id,
            "dataset_id": run.dataset_id,
            "name": run.name,
            "engine_version": run.engine_version,
            "threshold_config": run.threshold_config,
            "summary_metrics": run.summary_metrics,
            "per_detector_metrics": run.per_detector_metrics,
            "failure_samples": run.failure_samples,
            "calibration_results": run.calibration_results,
            "created_at": run.created_at.isoformat(),
        }
        return Response(
            content=json.dumps(payload, indent=2),
            media_type="application/json",
            headers={
                "Content-Disposition": f'attachment; filename="benchmark_run_{run.id[:8]}.json"'
            },
        )
    else:  # CSV format
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(
            [
                "Metric",
                "Value",
                "Numerator",
                "Denominator",
                "CI_Lower_95",
                "CI_Upper_95",
                "CI_Method",
            ]
        )

        metrics = run.summary_metrics or {}
        for metric_name in [
            "accuracy",
            "precision",
            "recall",
            "specificity",
            "f1",
            "tpr",
            "fpr",
            "npv",
        ]:
            m_data = metrics.get(metric_name, {})
            val = m_data.get("value")
            num = m_data.get("numerator")
            den = m_data.get("denominator")
            lower = m_data.get("ci_lower")
            upper = m_data.get("ci_upper")
            writer.writerow(
                [
                    metric_name.upper(),
                    f"{val:.4f}" if val is not None else "N/A",
                    num if num is not None else "",
                    den if den is not None else "",
                    f"{lower:.4f}" if lower is not None else "",
                    f"{upper:.4f}" if upper is not None else "",
                    "wilson",
                ]
            )

        return Response(
            content=output.getvalue(),
            media_type="text/csv",
            headers={
                "Content-Disposition": f'attachment; filename="benchmark_metrics_{run.id[:8]}.csv"'
            },
        )


@router.post("/seed-default", response_model=Dict[str, Any])
def seed_default_benchmark_suite(db: Session = Depends(get_db)):
    """
    Seeds a default standard benchmark suite, dataset, and baseline evaluation run
    if none exists yet, enabling immediate exploration of the Benchmark Laboratory.
    """
    existing_suite = (
        db.query(BenchmarkSuite)
        .filter(BenchmarkSuite.name == "Canary Standard Benchmark Suite")
        .first()
    )
    if existing_suite:
        return {"status": "exists", "suite_id": existing_suite.id}

    suite_id = str(uuid.uuid4())
    suite = BenchmarkSuite(
        id=suite_id,
        name="Canary Standard Benchmark Suite",
        description=(
            "Comprehensive evaluation suite including clean negative controls, "
            "marker leaks, near duplicates, and speed anomalies."
        ),
    )
    db.add(suite)
    db.flush()

    # Generate standard 100-sample benchmark dataset
    gen_req = SyntheticGenerateRequest(
        suite_id=suite_id,
        dataset_name="Standard Synthetic Benchmark v1.0",
        version="v1.0",
        random_seed=42,
        total_samples=100,
        clean_ratio=0.5,
        save_to_suite=True,
    )
    generator = SyntheticBenchmarkGenerator(gen_req)
    records, cat_counts, gt_counts, content_hash = generator.generate()

    dataset_id = str(uuid.uuid4())
    dataset = BenchmarkDataset(
        id=dataset_id,
        suite_id=suite_id,
        name=gen_req.dataset_name,
        version=gen_req.version,
        source_type="synthetic",
        content_hash=content_hash,
        sample_size=len(records),
        category_distribution=cat_counts,
        records_json=records,
        generator_config=gen_req.model_dump(),
    )
    db.add(dataset)
    db.flush()

    # Execute baseline run
    evaluator = BenchmarkEvaluator(records, ThresholdConfigSchema(evidence_threshold="Medium"))
    results = evaluator.evaluate()

    run_id = str(uuid.uuid4())
    run = BenchmarkRun(
        id=run_id,
        suite_id=suite_id,
        dataset_id=dataset_id,
        name="Baseline Evaluation (Medium Threshold)",
        engine_version="0.2.0",
        status="completed",
        threshold_config={"evidence_threshold": "Medium"},
        summary_metrics=results["summary_metrics"].model_dump(),
        per_detector_metrics={
            k: v.model_dump() for k, v in results["per_detector_metrics"].items()
        },
        failure_samples=[f.model_dump() for f in results["failure_samples"]],
        calibration_results=results["calibration_results"].model_dump(),
        execution_time_ms=results["execution_time_ms"],
    )
    db.add(run)
    db.commit()

    return {
        "status": "created",
        "suite_id": suite_id,
        "dataset_id": dataset_id,
        "run_id": run_id,
        "sample_size": len(records),
    }
