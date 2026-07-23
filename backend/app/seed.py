from __future__ import annotations

import argparse
import hashlib
import random
import uuid
from datetime import UTC, datetime, timedelta
from sqlalchemy import func, select
from app.core.security import get_password_hash
from app.db.session import SessionLocal
from app.models import (
    Annotation, Assignment, AssignmentStatus, Dataset, Document, DocumentStatus,
    Membership, Project, Review, ReviewDecision, Role, User, Workspace,
)

LABELS = ["billing", "technical_support", "account_access", "product_feedback", "cancellation", "other"]
SENTIMENTS = ["positive", "neutral", "negative"]
TOPICS = [
    "invoice discrepancy", "password reset", "slow export", "API timeout", "feature request",
    "subscription cancellation", "mobile login", "duplicate charge", "data import", "reporting question",
]
TEXT_TEMPLATES = [
    "Customer reports {topic}. The issue started {days} days ago and affects {count} users. They requested a response before Friday.",
    "Support transcript about {topic}. Reproduction is consistent in the staging account. Logs include request identifier DEMO-{ticket}.",
    "Email thread: the customer is asking about {topic}. Previous troubleshooting did not resolve the issue. Priority is {priority}.",
    "Product feedback describing {topic}. The user provided clear steps, expected behavior, and a business-impact estimate of {count} hours per week.",
]


def annotation_schema() -> dict[str, object]:
    return {
        "name": "Customer support classification",
        "version": 1,
        "fields": [
            {"name": "category", "type": "enum", "required": True, "options": LABELS},
            {"name": "sentiment", "type": "enum", "required": True, "options": SENTIMENTS},
            {"name": "contains_pii", "type": "boolean", "required": True},
            {"name": "summary", "type": "text", "required": True},
            {"name": "confidence", "type": "number", "required": True},
        ],
    }


def seed(documents: int, annotations: int, only_if_empty: bool) -> None:
    random.seed(42)
    db = SessionLocal()
    try:
        if only_if_empty and (db.scalar(select(func.count()).select_from(User)) or 0) > 0:
            print("Seed skipped: database already contains users")
            return
        workspace = db.scalar(select(Workspace).where(Workspace.slug == "acme-human-data"))
        if workspace is None:
            workspace = Workspace(name="Acme Human Data Operations", slug="acme-human-data", settings={"retention_days": 365, "double_review": True})
            db.add(workspace); db.flush()

        role_users: dict[Role, User] = {}
        for role in Role:
            email = f"{role.value}@example.com"
            user = db.scalar(select(User).where(User.email == email))
            if user is None:
                user = User(email=email, full_name=f"Demo {role.value.title()}", password_hash=get_password_hash("ChangeMe123!"), is_superuser=role == Role.OWNER)
                db.add(user); db.flush()
            role_users[role] = user
            membership = db.scalar(select(Membership).where(Membership.workspace_id == workspace.id, Membership.user_id == user.id))
            if membership is None:
                db.add(Membership(workspace_id=workspace.id, user_id=user.id, role=role))

        project = db.scalar(select(Project).where(Project.workspace_id == workspace.id, Project.name == "Customer Support Intelligence"))
        if project is None:
            project = Project(
                workspace_id=workspace.id,
                name="Customer Support Intelligence",
                description="Classify and summarize synthetic support communications for model evaluation.",
                instructions="Read the complete document. Select one category and sentiment. Flag possible PII and provide a concise factual summary.",
                annotation_schema=annotation_schema(),
                quality_threshold=0.9,
            )
            db.add(project); db.flush()

        dataset = db.scalar(select(Dataset).where(Dataset.project_id == project.id, Dataset.name == "Synthetic Support Corpus"))
        if dataset is None:
            dataset = Dataset(project_id=project.id, name="Synthetic Support Corpus", description="Deterministic portfolio-safe records", version=1, metadata_json={"source": "synthetic", "license": "CC0"})
            db.add(dataset); db.flush()

        existing_docs = db.scalar(select(func.count()).select_from(Document).where(Document.dataset_id == dataset.id)) or 0
        created_docs: list[Document] = list(db.scalars(select(Document).where(Document.dataset_id == dataset.id)))
        for index in range(existing_docs, documents):
            topic = TOPICS[index % len(TOPICS)]
            text = TEXT_TEMPLATES[index % len(TEXT_TEMPLATES)].format(topic=topic, days=(index % 17) + 1, count=(index % 35) + 1, ticket=1000 + index, priority=["low", "normal", "high", "urgent"][index % 4])
            checksum = hashlib.sha256(text.encode()).hexdigest()
            doc = Document(
                dataset_id=dataset.id,
                external_id=f"CASE-{index + 1:05d}",
                filename=f"case-{index + 1:05d}.txt",
                content_type="text/plain",
                size_bytes=len(text.encode()),
                checksum=checksum,
                object_key=f"seed/{dataset.id}/case-{index + 1:05d}.txt",
                status=DocumentStatus.READY,
                extracted_text=text,
                page_count=1,
                language="en",
                confidence=1.0,
                metadata_json={"channel": ["email", "chat", "phone", "web"][index % 4], "region": ["NA", "EU", "APAC"][index % 3], "synthetic": True},
            )
            db.add(doc)
            created_docs.append(doc)
        db.flush()

        annotator = role_users[Role.ANNOTATOR]
        reviewer = role_users[Role.REVIEWER]
        existing_annotations = db.scalar(select(func.count()).select_from(Annotation)) or 0
        max_annotations = min(annotations, len(created_docs) * 3)
        for index in range(existing_annotations, max_annotations):
            doc = created_docs[index % len(created_docs)]
            assignment = db.scalar(select(Assignment).where(Assignment.document_id == doc.id, Assignment.assignee_id == annotator.id))
            if assignment is None:
                assignment = Assignment(document_id=doc.id, assignee_id=annotator.id, status=AssignmentStatus.SUBMITTED, priority=40 + index % 61, due_at=datetime.now(UTC) + timedelta(days=7))
                db.add(assignment); db.flush()
            version = (db.scalar(select(func.max(Annotation.version)).where(Annotation.assignment_id == assignment.id)) or 0) + 1
            category = LABELS[index % len(LABELS)]
            sentiment = SENTIMENTS[index % len(SENTIMENTS)]
            ann = Annotation(
                assignment_id=assignment.id,
                author_id=annotator.id,
                version=version,
                payload={
                    "category": category,
                    "sentiment": sentiment,
                    "contains_pii": index % 11 == 0,
                    "summary": f"Synthetic example {index + 1}: {TOPICS[index % len(TOPICS)]}.",
                    "confidence": round(0.72 + (index % 28) / 100, 2),
                },
                quality_score=0.8 + (index % 20) / 100,
                is_submitted=True,
                submitted_at=datetime.now(UTC),
            )
            db.add(ann); db.flush()
            if index % 2 == 0:
                db.add(Review(
                    annotation_id=ann.id,
                    reviewer_id=reviewer.id,
                    decision=ReviewDecision.APPROVED if index % 10 else ReviewDecision.CHANGES_REQUESTED,
                    notes="Synthetic quality-control review.",
                    score=0.9 if index % 10 else 0.65,
                ))
                assignment.status = AssignmentStatus.REVIEWED if index % 10 else AssignmentStatus.IN_PROGRESS
        db.commit()
        print(f"Seed complete: {documents} documents requested, {max_annotations} annotations requested")
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--documents", type=int, default=600)
    parser.add_argument("--annotations", type=int, default=1600)
    parser.add_argument("--only-if-empty", action="store_true")
    args = parser.parse_args()
    seed(max(args.documents, 1), max(args.annotations, 1), args.only_if_empty)


if __name__ == "__main__":
    main()
