#!/usr/bin/env python3
from __future__ import annotations
import ast
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
errors=[]
for file in (ROOT/"backend").rglob("*.py"):
    try: ast.parse(file.read_text())
    except SyntaxError as exc: errors.append(f"{file.relative_to(ROOT)}: {exc}")
for file in [ROOT/"frontend/package.json", ROOT/"examples/annotation-schemas/support-classification.json", ROOT/"examples/annotation-schemas/document-extraction.json"]:
    try: json.loads(file.read_text())
    except Exception as exc: errors.append(f"{file.relative_to(ROOT)}: {exc}")
required=["docker-compose.yml","backend/app/main.py","frontend/app/dashboard/page.tsx",".github/workflows/ci.yml","docs/threat-model.md"]
for rel in required:
    if not (ROOT/rel).exists(): errors.append(f"missing {rel}")
if errors:
    print("Verification failed:")
    for error in errors: print(" -",error)
    raise SystemExit(1)
print("Project verification passed")
