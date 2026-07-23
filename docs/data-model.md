# Data model

```mermaid
erDiagram
  WORKSPACE ||--o{ MEMBERSHIP : has
  USER ||--o{ MEMBERSHIP : joins
  WORKSPACE ||--o{ PROJECT : owns
  PROJECT ||--o{ DATASET : versions
  DATASET ||--o{ DOCUMENT : contains
  DOCUMENT ||--o{ PROCESSING_JOB : processes
  DOCUMENT ||--o{ ASSIGNMENT : assigned
  USER ||--o{ ASSIGNMENT : receives
  ASSIGNMENT ||--o{ ANNOTATION : versions
  USER ||--o{ ANNOTATION : authors
  ANNOTATION ||--o{ REVIEW : receives
  USER ||--o{ REVIEW : performs
  WORKSPACE ||--o{ AUDIT_EVENT : records
```

## Core invariants

- Email addresses and workspace slugs are unique.
- One membership exists per user/workspace pair.
- A document checksum is unique within a dataset.
- One active assignment exists per document/assignee pair.
- Annotation versions are unique per assignment.
- One review exists per annotation/reviewer pair.
- Resource access is always proven by joining to a project in the selected workspace.

## Dataset versioning

A dataset record is an immutable logical version. New imports or schema changes should create a new dataset version rather than mutating an approved release. The demonstration API increments the version number when a dataset is created under a project.
