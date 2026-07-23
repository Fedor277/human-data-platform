from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Generic, TypeVar
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from app.models import AssignmentStatus, DocumentStatus, JobStatus, ReviewDecision, Role

T = TypeVar("T")


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserRead


class UserRead(ORMModel):
    id: uuid.UUID
    email: EmailStr
    full_name: str
    is_active: bool
    is_superuser: bool


class MembershipRead(ORMModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    user_id: uuid.UUID
    role: Role


class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    slug: str = Field(pattern=r"^[a-z0-9-]+$", max_length=120)


class WorkspaceRead(ORMModel):
    id: uuid.UUID
    name: str
    slug: str
    settings: dict[str, Any]
    is_active: bool
    created_at: datetime


class ProjectCreate(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    description: str = ""
    instructions: str = ""
    annotation_schema: dict[str, Any] = Field(default_factory=dict)
    quality_threshold: float = Field(default=0.85, ge=0, le=1)


class ProjectRead(ORMModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    name: str
    description: str
    instructions: str
    annotation_schema: dict[str, Any]
    quality_threshold: float
    is_active: bool
    created_at: datetime


class DatasetCreate(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    description: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)


class DatasetRead(ORMModel):
    id: uuid.UUID
    project_id: uuid.UUID
    name: str
    description: str
    version: int
    metadata_json: dict[str, Any]
    created_at: datetime


class DocumentRead(ORMModel):
    id: uuid.UUID
    dataset_id: uuid.UUID
    external_id: str | None
    filename: str
    content_type: str
    size_bytes: int
    status: DocumentStatus
    page_count: int
    language: str
    confidence: float | None
    metadata_json: dict[str, Any]
    error_message: str | None
    created_at: datetime


class DocumentDetail(DocumentRead):
    extracted_text: str


class PresignedUploadRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=512)
    content_type: str
    size_bytes: int = Field(gt=0, le=50 * 1024 * 1024)
    checksum: str = Field(min_length=64, max_length=64)
    external_id: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class PresignedUploadResponse(BaseModel):
    document: DocumentRead
    upload_url: str
    upload_headers: dict[str, str]


class JobRead(ORMModel):
    id: uuid.UUID
    document_id: uuid.UUID
    kind: str
    status: JobStatus
    attempts: int
    progress: int
    result: dict[str, Any]
    error_message: str | None
    created_at: datetime


class AssignmentCreate(BaseModel):
    document_id: uuid.UUID
    assignee_id: uuid.UUID
    priority: int = Field(default=50, ge=0, le=100)
    due_at: datetime | None = None


class AssignmentRead(ORMModel):
    id: uuid.UUID
    document_id: uuid.UUID
    assignee_id: uuid.UUID
    status: AssignmentStatus
    priority: int
    due_at: datetime | None
    created_at: datetime


class AnnotationCreate(BaseModel):
    payload: dict[str, Any]
    expected_version: int = Field(default=0, ge=0)
    submit: bool = False


class AnnotationRead(ORMModel):
    id: uuid.UUID
    assignment_id: uuid.UUID
    author_id: uuid.UUID
    version: int
    payload: dict[str, Any]
    quality_score: float | None
    is_submitted: bool
    submitted_at: datetime | None
    created_at: datetime


class ReviewCreate(BaseModel):
    decision: ReviewDecision
    notes: str = ""
    score: float | None = Field(default=None, ge=0, le=1)


class ReviewRead(ORMModel):
    id: uuid.UUID
    annotation_id: uuid.UUID
    reviewer_id: uuid.UUID
    decision: ReviewDecision
    notes: str
    score: float | None
    created_at: datetime


class SearchHit(BaseModel):
    document: DocumentRead
    rank: float
    snippet: str


class DashboardMetrics(BaseModel):
    projects: int
    datasets: int
    documents: int
    ready_documents: int
    queued_jobs: int
    open_assignments: int
    submitted_annotations: int
    approval_rate: float
