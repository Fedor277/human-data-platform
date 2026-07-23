from fastapi import APIRouter
from app.api.routes import annotations, audit, auth, dashboard, documents, exports, jobs, projects, search, workspaces

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(workspaces.router)
api_router.include_router(projects.router)
api_router.include_router(documents.router)
api_router.include_router(annotations.router)
api_router.include_router(search.router)
api_router.include_router(jobs.router)
api_router.include_router(dashboard.router)
api_router.include_router(exports.router)
api_router.include_router(audit.router)
