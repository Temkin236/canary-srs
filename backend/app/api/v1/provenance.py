from typing import List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_optional_current_user
from app.db.session import get_db
from app.models.organization import OrganizationMembership
from app.models.provenance import (
    DatasetProvenance,
    DatasetVersion,
    ProcessingSnapshot,
    ProvenanceEvent,
)
from app.models.user import User
from app.schemas.provenance import (
    DatasetProvenanceResponse,
    DatasetVersionResponse,
    LineageGraphResponse,
    ProcessingSnapshotResponse,
    ProvenanceEventResponse,
    ProvenanceListResponse,
    ProvenanceVerificationResponse,
)
from app.services.isolation import verify_provenance_access
from app.services.provenance import (
    build_lineage_graph,
    export_provenance_csv,
    export_provenance_markdown_report,
    verify_event_chain,
)
from app.services.rbac import Permission

router = APIRouter(prefix="/provenance", tags=["Dataset Provenance"])


def _get_and_authorize_provenance(
    provenance_id: str,
    user: Optional[User],
    organization_id: Optional[str],
    permission: Permission,
    db: Session,
) -> DatasetProvenance:
    prov = db.query(DatasetProvenance).filter(DatasetProvenance.id == provenance_id).first()
    if not prov:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dataset provenance not found",
        )
    verify_provenance_access(
        provenance=prov,
        user=user,
        organization_id=organization_id,
        db=db,
        required_permission=permission,
    )
    return prov


@router.get("", response_model=ProvenanceListResponse)
def list_provenance_records(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    x_organization_id: Optional[str] = Header(None, alias="X-Organization-Id"),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    """
    Lists dataset provenance records scoped to the active organization.
    Enforces tenant isolation and PROVENANCE_READ permission.
    """
    if x_organization_id:
        if not current_user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required for organization dataset provenance",
            )
        membership = (
            db.query(OrganizationMembership)
            .filter(
                OrganizationMembership.organization_id == x_organization_id,
                OrganizationMembership.user_id == current_user.id,
                OrganizationMembership.status == "active",
            )
            .first()
        )
        if not membership:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organization not found",
            )

    query = db.query(DatasetProvenance)
    if x_organization_id:
        query = query.filter(DatasetProvenance.organization_id == x_organization_id)
    else:
        # Anonymous / unassociated provenance only
        query = query.filter(DatasetProvenance.organization_id.is_(None))

    if search:
        query = query.filter(DatasetProvenance.dataset_name.ilike(f"%{search}%"))
    if status_filter:
        query = query.filter(DatasetProvenance.status == status_filter)

    total = query.count()
    offset = (page - 1) * page_size
    items = (
        query.order_by(DatasetProvenance.created_at.desc()).offset(offset).limit(page_size).all()
    )

    return ProvenanceListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{provenance_id}", response_model=DatasetProvenanceResponse)
def get_provenance_detail(
    provenance_id: str,
    x_organization_id: Optional[str] = Header(None, alias="X-Organization-Id"),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    """
    Retrieves full details for a dataset provenance record.
    """
    prov = _get_and_authorize_provenance(
        provenance_id=provenance_id,
        user=current_user,
        organization_id=x_organization_id,
        permission=Permission.PROVENANCE_READ,
        db=db,
    )
    verification = verify_event_chain(db, prov.id)
    resp = DatasetProvenanceResponse.model_validate(prov)
    resp.latest_verification = verification.model_dump()
    return resp


@router.get("/{provenance_id}/versions", response_model=List[DatasetVersionResponse])
def get_provenance_versions(
    provenance_id: str,
    x_organization_id: Optional[str] = Header(None, alias="X-Organization-Id"),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    """
    Lists all immutable versions of a logical dataset.
    """
    prov = _get_and_authorize_provenance(
        provenance_id=provenance_id,
        user=current_user,
        organization_id=x_organization_id,
        permission=Permission.PROVENANCE_READ,
        db=db,
    )
    versions = (
        db.query(DatasetVersion)
        .filter(DatasetVersion.provenance_id == prov.id)
        .order_by(DatasetVersion.version_number.asc())
        .all()
    )
    return versions


@router.get("/{provenance_id}/versions/{version_id}", response_model=DatasetVersionResponse)
def get_provenance_version_detail(
    provenance_id: str,
    version_id: str,
    x_organization_id: Optional[str] = Header(None, alias="X-Organization-Id"),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    """
    Retrieves a specific version of a logical dataset.
    """
    prov = _get_and_authorize_provenance(
        provenance_id=provenance_id,
        user=current_user,
        organization_id=x_organization_id,
        permission=Permission.PROVENANCE_READ,
        db=db,
    )
    version = (
        db.query(DatasetVersion)
        .filter(DatasetVersion.provenance_id == prov.id, DatasetVersion.id == version_id)
        .first()
    )
    if not version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dataset version not found",
        )
    return version


@router.get("/{provenance_id}/events", response_model=List[ProvenanceEventResponse])
def get_provenance_events(
    provenance_id: str,
    x_organization_id: Optional[str] = Header(None, alias="X-Organization-Id"),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    """
    Retrieves the complete append-only, tamper-evident event chain for a dataset.
    """
    prov = _get_and_authorize_provenance(
        provenance_id=provenance_id,
        user=current_user,
        organization_id=x_organization_id,
        permission=Permission.PROVENANCE_READ,
        db=db,
    )
    events = (
        db.query(ProvenanceEvent)
        .filter(ProvenanceEvent.provenance_id == prov.id)
        .order_by(ProvenanceEvent.event_sequence.asc())
        .all()
    )
    return events


@router.get("/{provenance_id}/lineage", response_model=LineageGraphResponse)
def get_provenance_lineage(
    provenance_id: str,
    x_organization_id: Optional[str] = Header(None, alias="X-Organization-Id"),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    """
    Builds an explainable DAG / timeline of the dataset lifecycle.
    """
    prov = _get_and_authorize_provenance(
        provenance_id=provenance_id,
        user=current_user,
        organization_id=x_organization_id,
        permission=Permission.PROVENANCE_READ,
        db=db,
    )
    return build_lineage_graph(db, prov.id)


@router.post("/{provenance_id}/verify", response_model=ProvenanceVerificationResponse)
def verify_provenance_endpoint(
    provenance_id: str,
    x_organization_id: Optional[str] = Header(None, alias="X-Organization-Id"),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    """
    Executes server-side cryptographic verification of the event chain and content hashes.
    Detects any altered payloads, broken hash links, or reordered events.
    """
    prov = _get_and_authorize_provenance(
        provenance_id=provenance_id,
        user=current_user,
        organization_id=x_organization_id,
        permission=Permission.PROVENANCE_VERIFY,
        db=db,
    )
    result = verify_event_chain(db, prov.id)
    # Update provenance status if corrupted
    if not result.chain_valid or not result.version_hashes_valid:
        prov.status = "integrity_failed"
        db.commit()
    return result


@router.get("/{provenance_id}/verification", response_model=ProvenanceVerificationResponse)
def get_provenance_verification_status(
    provenance_id: str,
    x_organization_id: Optional[str] = Header(None, alias="X-Organization-Id"),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    """
    Gets latest verification results for the dataset provenance chain.
    """
    prov = _get_and_authorize_provenance(
        provenance_id=provenance_id,
        user=current_user,
        organization_id=x_organization_id,
        permission=Permission.PROVENANCE_READ,
        db=db,
    )
    return verify_event_chain(db, prov.id)


@router.get("/{provenance_id}/processing-history", response_model=List[ProcessingSnapshotResponse])
def get_processing_history(
    provenance_id: str,
    x_organization_id: Optional[str] = Header(None, alias="X-Organization-Id"),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    """
    Lists detection and benchmark execution snapshots for this dataset.
    """
    prov = _get_and_authorize_provenance(
        provenance_id=provenance_id,
        user=current_user,
        organization_id=x_organization_id,
        permission=Permission.PROVENANCE_READ,
        db=db,
    )
    snapshots = (
        db.query(ProcessingSnapshot)
        .filter(ProcessingSnapshot.provenance_id == prov.id)
        .order_by(ProcessingSnapshot.created_at.desc())
        .all()
    )
    return snapshots


@router.get("/{provenance_id}/export")
def export_provenance_endpoint(
    provenance_id: str,
    format: str = Query("json", pattern="^(json|csv)$"),
    x_organization_id: Optional[str] = Header(None, alias="X-Organization-Id"),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    """
    Exports provenance data and event trail as JSON or formula-injection-safe CSV.
    """
    prov = _get_and_authorize_provenance(
        provenance_id=provenance_id,
        user=current_user,
        organization_id=x_organization_id,
        permission=Permission.PROVENANCE_EXPORT,
        db=db,
    )
    events = (
        db.query(ProvenanceEvent)
        .filter(ProvenanceEvent.provenance_id == prov.id)
        .order_by(ProvenanceEvent.event_sequence.asc())
        .all()
    )
    versions = (
        db.query(DatasetVersion)
        .filter(DatasetVersion.provenance_id == prov.id)
        .order_by(DatasetVersion.version_number.asc())
        .all()
    )

    if format == "csv":
        csv_data = export_provenance_csv(prov, events, versions)
        return Response(
            content=csv_data,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="provenance_{prov.id[:8]}.csv"'},
        )

    # JSON export
    verification = verify_event_chain(db, prov.id)
    snapshots = (
        db.query(ProcessingSnapshot).filter(ProcessingSnapshot.provenance_id == prov.id).all()
    )

    export_obj = {
        "provenance": DatasetProvenanceResponse.model_validate(prov).model_dump(),
        "versions": [DatasetVersionResponse.model_validate(v).model_dump() for v in versions],
        "events": [ProvenanceEventResponse.model_validate(e).model_dump() for e in events],
        "snapshots": [ProcessingSnapshotResponse.model_validate(s).model_dump() for s in snapshots],
        "verification": verification.model_dump(),
    }
    return export_obj


@router.get("/{provenance_id}/report")
def export_provenance_report_endpoint(
    provenance_id: str,
    x_organization_id: Optional[str] = Header(None, alias="X-Organization-Id"),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    """
    Generates a human-readable markdown audit report for this dataset provenance.
    """
    prov = _get_and_authorize_provenance(
        provenance_id=provenance_id,
        user=current_user,
        organization_id=x_organization_id,
        permission=Permission.PROVENANCE_EXPORT,
        db=db,
    )
    events = (
        db.query(ProvenanceEvent)
        .filter(ProvenanceEvent.provenance_id == prov.id)
        .order_by(ProvenanceEvent.event_sequence.asc())
        .all()
    )
    versions = (
        db.query(DatasetVersion)
        .filter(DatasetVersion.provenance_id == prov.id)
        .order_by(DatasetVersion.version_number.asc())
        .all()
    )
    snapshots = (
        db.query(ProcessingSnapshot)
        .filter(ProcessingSnapshot.provenance_id == prov.id)
        .order_by(ProcessingSnapshot.created_at.desc())
        .all()
    )
    verification = verify_event_chain(db, prov.id)

    report_md = export_provenance_markdown_report(
        provenance=prov,
        events=events,
        versions=versions,
        snapshots=snapshots,
        verification=verification,
    )

    return Response(
        content=report_md,
        media_type="text/markdown",
        headers={
            "Content-Disposition": f'attachment; filename="provenance_report_{prov.id[:8]}.md"'
        },
    )
