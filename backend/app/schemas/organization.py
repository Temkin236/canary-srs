import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class OrganizationCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=128)
    slug: Optional[str] = Field(None, min_length=2, max_length=128, pattern=r"^[a-z0-9-]+$")
    description: Optional[str] = None
    settings: Optional[Dict[str, Any]] = None


class OrganizationUpdateRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=128)
    description: Optional[str] = None
    settings: Optional[Dict[str, Any]] = None


class OrganizationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    slug: str
    description: Optional[str] = None
    status: str
    settings: Dict[str, Any]
    created_at: datetime.datetime
    updated_at: datetime.datetime
    current_user_role: Optional[str] = None
    members_count: Optional[int] = None


class OrganizationSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    slug: str
    role: str
    joined_at: datetime.datetime


class TransferOwnershipRequest(BaseModel):
    target_user_id: str


class MembershipResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    user_id: str
    role: str
    status: str
    joined_at: datetime.datetime
    created_at: datetime.datetime
    user_email: Optional[str] = None
    user_name: Optional[str] = None


class MembershipUpdateRequest(BaseModel):
    role: str = Field(..., pattern=r"^(admin|reviewer|analyst)$")


class InvitationCreateRequest(BaseModel):
    email: str = Field(..., pattern=EMAIL_PATTERN, description="Valid email address")
    role: str = Field(..., pattern=r"^(admin|reviewer|analyst)$")


class InvitationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    invited_email: str
    role: str
    status: str
    expires_at: datetime.datetime
    accepted_at: Optional[datetime.datetime] = None
    created_at: datetime.datetime
    raw_invitation_url: Optional[str] = None


class InvitationAcceptRequest(BaseModel):
    token: str


class OrganizationAuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    actor_user_id: Optional[str] = None
    actor_email: Optional[str] = None
    action: str
    resource_type: str
    resource_id: Optional[str] = None
    metadata_json: Dict[str, Any]
    created_at: datetime.datetime


class PaginatedAuditLogsResponse(BaseModel):
    items: List[OrganizationAuditLogResponse]
    total: int
    page: int
    page_size: int
