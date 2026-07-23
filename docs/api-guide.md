# API guide

## Authentication

```bash
curl -s http://localhost:8000/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"owner@example.com","password":"ChangeMe123!"}'
```

Use the returned token and a workspace ID on scoped requests:

```bash
curl -s http://localhost:8000/api/v1/projects \
  -H "Authorization: Bearer $TOKEN" \
  -H "X-Workspace-ID: $WORKSPACE_ID"
```

## Direct upload

```bash
curl -s -X POST "http://localhost:8000/api/v1/documents/upload?dataset_id=$DATASET_ID" \
  -H "Authorization: Bearer $TOKEN" \
  -H "X-Workspace-ID: $WORKSPACE_ID" \
  -F "file=@examples/sample-files/customer-message.txt"
```

## Queue processing

```bash
curl -s -X POST "http://localhost:8000/api/v1/documents/$DOCUMENT_ID/process" \
  -H "Authorization: Bearer $TOKEN" \
  -H "X-Workspace-ID: $WORKSPACE_ID"
```

## Save and submit an annotation

```bash
curl -s -X POST "http://localhost:8000/api/v1/annotations/assignments/$ASSIGNMENT_ID" \
  -H "Authorization: Bearer $TOKEN" \
  -H "X-Workspace-ID: $WORKSPACE_ID" \
  -H 'Content-Type: application/json' \
  -d '{
    "payload": {
      "category": "billing",
      "sentiment": "negative",
      "contains_pii": false,
      "summary": "Customer reports a duplicate charge.",
      "confidence": 0.96
    },
    "expected_version": 0,
    "submit": true
  }'
```
