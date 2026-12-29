from __future__ import annotations

import base64
import json
import os
import time
import zipfile
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

from .auth import access_policy
from .build_identity import build_identity
from .business import finance_analysis, legal_analysis
from .ingest import enqueue_bytes, ingest_bytes
from .model_config import local_model_path, model_environment
from .rerank import CrossEncoderReranker
from .retrieval import search
from .semantic import SemanticEmbedder
from .snapshots import create_recovery_checkpoint, create_snapshot, validate_snapshot
from .store import ProvenyxisStore
from .updater import UpdateError, fetch_manifest
from .workspaces import WorkspaceError, WorkspaceRegistry

app = FastAPI(title="PROVENYXIS Enterprise Document Intelligence API", version="0.1.0")
store = ProvenyxisStore(os.getenv("PROVENYXIS_DB_PATH", "data/runtime/provenyxis.sqlite3"))
_semantic_provider = None
_reranker = None
_public_demo = os.getenv("PROVENYXIS_PUBLIC_DEMO", "0") == "1"
_request_window: list[float] = []
DEFAULT_COLLECTION = "Workspace sources"
DEFAULT_DEPARTMENT = "General"


def workspace_registry() -> WorkspaceRegistry:
    registry_path = os.getenv(
        "PROVENYXIS_WORKSPACE_REGISTRY",
        str(Path.home() / ".provenyxis" / "workspaces.json"),
    )
    return WorkspaceRegistry(registry_path, store.path)


def active_workspace_name() -> str:
    try:
        return next((item["name"] for item in workspace_registry().list() if item["active"]), "Primary")
    except WorkspaceError:
        return "Primary"


def recovery_root() -> Path:
    root = store.path.parent / "recovery"
    root.mkdir(parents=True, exist_ok=True)
    return root


@app.middleware("http")
async def public_demo_guard(request: Request, call_next):
    """Keep the hosted synthetic demo read-only and bounded by default."""
    if _public_demo:
        now = time.monotonic()
        _request_window[:] = [stamp for stamp in _request_window if now - stamp < 60]
        if len(_request_window) >= int(os.getenv("PROVENYXIS_PUBLIC_RATE_LIMIT", "120")):
            return JSONResponse({"detail": "public demo rate limit exceeded"}, status_code=429)
        _request_window.append(now)
        if (
            request.method in {"POST", "PUT", "PATCH", "DELETE"}
            and request.url.path.startswith("/v1/documents")
            and os.getenv("PROVENYXIS_PUBLIC_DEMO_UPLOADS", "0") != "1"
        ):
            return JSONResponse({"detail": "public demo uploads are disabled"}, status_code=403)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


class RetrievalRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    mode: str = Field(default="hybrid", pattern="^(bm25|dense|semantic|hybrid|rerank)$")
    top_k: int = Field(default=5, ge=1, le=25)
    department: str | None = None
    project: str | None = None
    access_policy: str = "public"


class FinanceVarianceRequest(BaseModel):
    budget: float = Field(ge=0)
    actual: float = Field(ge=0)
    source_chunk_ids: list[str] = Field(default_factory=list, max_length=20)


class LegalComparisonRequest(BaseModel):
    previous_text: str = Field(min_length=1, max_length=100_000)
    current_text: str = Field(min_length=1, max_length=100_000)


class FinanceAnalysisRequest(BaseModel):
    project: str | None = Field(default=None, max_length=200)
    department: str | None = Field(default=None, max_length=200)
    access_policy: str = "public"


class LegalAnalysisRequest(BaseModel):
    document_id: str = Field(min_length=1, max_length=200)
    previous_version_id: str | None = Field(default=None, max_length=200)
    current_version_id: str | None = Field(default=None, max_length=200)
    access_policy: str = "public"


class ProjectRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    department: str = Field(min_length=1, max_length=100)


class ProjectRenameRequest(BaseModel):
    new_name: str = Field(min_length=1, max_length=200)


class DocumentClassificationRequest(BaseModel):
    project: str = Field(min_length=1, max_length=200)
    department: str = Field(min_length=1, max_length=100)


class WorkspaceRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class WorkspaceDeleteRequest(BaseModel):
    confirmation: str = Field(min_length=1, max_length=100)


class DepartmentRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    access_policy: str = "public"


class DepartmentRenameRequest(BaseModel):
    new_name: str = Field(min_length=1, max_length=100)


class DepartmentReassignRequest(BaseModel):
    target_name: str = Field(min_length=1, max_length=100)


class ProjectFileRequest(BaseModel):
    filename: str = Field(default="provenyxis-project.pvp", min_length=1, max_length=180)


@app.get("/health")
def health():
    return {"status": "ok", "service": "provenyxis"}


@app.get("/readiness")
def readiness():
    return {"ready": True, "database": str(store.path)}


@app.get("/build-info")
def build_info():
    """Expose non-sensitive release identity for deployment verification."""
    return build_identity(app.version or "unknown")


@app.get("/v1/updates/check")
def update_check():
    """Check an operator-configured HTTPS manifest; the public demo is disabled."""
    identity = build_identity(app.version or "unknown")
    feed_url = os.getenv("PROVENYXIS_UPDATE_MANIFEST_URL", "").strip()
    if not feed_url:
        return {"enabled": False, "status": "not_configured", "available": False, "current_version": identity["version"], "channel": "preview" if "-preview." in identity["version"] else "stable"}
    configured_channel = os.getenv("PROVENYXIS_UPDATE_CHANNEL", "").strip().lower()
    channel = configured_channel or ("preview" if "-preview." in identity["version"] else "stable")
    current = identity["version"]
    try:
        trusted_key_id = os.getenv("PROVENYXIS_UPDATE_TRUSTED_KEY_ID", "").strip()
        trusted_key = os.getenv("PROVENYXIS_UPDATE_TRUSTED_PUBLIC_KEY", "").strip()
        if not trusted_key_id or not trusted_key:
            raise UpdateError("production update trust is not configured")
        try:
            trusted_public_key = base64.b64decode(trusted_key, validate=True)
        except (ValueError, TypeError) as exc:
            raise UpdateError("production update trust key is invalid") from exc
        manifest = fetch_manifest(feed_url, require_signature=True)
        signature_verified = manifest.verify_signature({trusted_key_id: trusted_public_key})
        if not signature_verified:
            raise UpdateError("production update manifest signature is not trusted")
        available = manifest.is_newer_than(current, channel)
        return {"enabled": True, "status": "available" if available else "current", "available": available, "channel": channel, "current_version": current, "version": manifest.version, "artifact_name": manifest.artifact_name, "artifact_size": manifest.artifact_size, "artifact_sha256": manifest.artifact_sha256, "source_commit": manifest.source_commit, "signed": bool(manifest.signature), "signature_verified": signature_verified, "release_notes": manifest.release_notes, "automatic_install": False}
    except (UpdateError, OSError, TimeoutError) as exc:
        return {"enabled": True, "status": "error", "available": False, "detail": str(exc)}


@app.post("/v1/documents")
async def upload_document(request: Request):
    payload = await request.body()
    filename = request.headers.get("x-filename", "upload.txt")
    department = request.headers.get("x-department", "").strip() or DEFAULT_DEPARTMENT
    project = request.headers.get("x-project", "").strip() or DEFAULT_COLLECTION
    document_type = request.headers.get("x-document-type", "report")
    policy = access_policy(request, request.headers.get("x-access-policy", "public"))
    if len(payload) > 10_000_000:
        raise HTTPException(413, "file too large")
    try:
        result = ingest_bytes(
            store,
            filename,
            payload,
            department,
            project,
            document_type,
            policy,
        )
        try:
            create_recovery_checkpoint(store.path, recovery_root() / "autosave-latest.pvp", active_workspace_name())
        except OSError:
            pass
        return result
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(400, str(exc)) from exc


@app.post("/v1/documents/async")
async def enqueue_document(request: Request):
    payload = await request.body()
    if len(payload) > 10_000_000:
        raise HTTPException(413, "file too large")
    filename = request.headers.get("x-filename", "upload.txt")
    policy = access_policy(request, request.headers.get("x-access-policy", "public"))
    department = request.headers.get("x-department", "").strip() or DEFAULT_DEPARTMENT
    project = request.headers.get("x-project", "").strip() or DEFAULT_COLLECTION
    result = enqueue_bytes(
        store,
        filename,
        payload,
        department,
        project,
        request.headers.get("x-document-type", "report"),
        policy,
    )
    try:
        create_recovery_checkpoint(store.path, recovery_root() / "autosave-latest.pvp", active_workspace_name())
    except OSError:
        pass
    return result


@app.post("/v1/retrieve")
def retrieve(request: RetrievalRequest, http_request: Request):
    policy = access_policy(http_request, request.access_policy)
    chunks = store.active_chunks(request.department, request.project, policy)
    embedder = None
    if request.mode == "semantic" or os.getenv("PROVENYXIS_SEMANTIC_MODEL"):
        global _semantic_provider
        if _semantic_provider is None:
            try:
                _semantic_provider = SemanticEmbedder(
                    os.getenv(
                        "PROVENYXIS_SEMANTIC_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
                    )
                )
            except RuntimeError as exc:
                raise HTTPException(503, str(exc)) from exc
        embedder = _semantic_provider
    if request.mode == "rerank":
        global _reranker
        if _reranker is None:
            try:
                _reranker = CrossEncoderReranker(
                    os.getenv("PROVENYXIS_RERANKER_MODEL", "cross-encoder/ms-marco-MiniLM-L6-v2"),
                    os.getenv("PROVENYXIS_MODEL_LOCAL_ONLY", "0") == "1",
                )
            except RuntimeError as exc:
                raise HTTPException(503, str(exc)) from exc
        candidates = search(request.query, chunks, "hybrid", min(request.top_k * 5, 25), embedder)
        results = _reranker.rerank(request.query, candidates)[: request.top_k]
        return {"query": request.query, "mode": request.mode, "results": [result.as_dict() for result in results]}
    mode = "dense" if request.mode == "semantic" else request.mode
    return {
        "query": request.query,
        "mode": request.mode,
        "results": [
            result.as_dict()
            for result in search(request.query, chunks, mode, request.top_k, embedder)
        ],
    }


@app.get("/ui")
def ui():
    frontend_dir = Path(os.getenv("PROVENYXIS_FRONTEND_DIR", str(Path(__file__).parents[2] / "frontend")))
    return FileResponse(frontend_dir / "index.html")


@app.get("/styles.css")
def styles():
    frontend_dir = Path(os.getenv("PROVENYXIS_FRONTEND_DIR", str(Path(__file__).parents[2] / "frontend")))
    return FileResponse(frontend_dir / "styles.css", media_type="text/css")


@app.get("/app.js")
def frontend_script():
    frontend_dir = Path(os.getenv("PROVENYXIS_FRONTEND_DIR", str(Path(__file__).parents[2] / "frontend")))
    return FileResponse(frontend_dir / "app.js", media_type="application/javascript")


@app.get("/provenyxis-mark.svg")
def brand_mark():
    frontend_dir = Path(os.getenv("PROVENYXIS_FRONTEND_DIR", str(Path(__file__).parents[2] / "frontend")))
    return FileResponse(frontend_dir / "provenyxis-mark.svg", media_type="image/svg+xml")


@app.get("/v1/documents")
def documents(request: Request):
    policy = access_policy(request)
    return {"documents": store.list_documents(policy)}


@app.get("/v1/projects")
def projects(request: Request):
    policy = access_policy(request)
    return {"projects": store.list_projects(policy), "departments": store.list_departments(policy)}


@app.get("/v1/departments")
def departments(request: Request):
    return {"departments": store.list_departments(access_policy(request))}


@app.get("/v1/departments/details")
def department_details(request: Request):
    return {"departments": store.list_department_details(access_policy(request))}


@app.post("/v1/departments")
def create_department(payload: DepartmentRequest, request: Request):
    policy = access_policy(request, payload.access_policy)
    try:
        return {"name": store.create_department(payload.name, policy)}
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.patch("/v1/departments/{department_name}")
def rename_department(department_name: str, payload: DepartmentRenameRequest, request: Request):
    policy = access_policy(request)
    try:
        return {"name": store.rename_department(department_name, payload.new_name, policy)}
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.post("/v1/departments/{department_name}/archive")
def archive_department(department_name: str, request: Request):
    try:
        return {"name": store.archive_department(department_name, access_policy(request))}
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.post("/v1/departments/{department_name}/reassign")
def reassign_department(department_name: str, payload: DepartmentReassignRequest, request: Request):
    try:
        return store.reassign_department(department_name, payload.target_name, access_policy(request))
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.get("/v1/workspaces")
def workspaces():
    try:
        registry = workspace_registry()
        items = registry.list()
        current = next((item for item in items if item["active"]), None)
        return {"workspaces": items, "active": current, "primary_id": next((item["id"] for item in items if item["primary"]), None)}
    except WorkspaceError as exc:
        raise HTTPException(503, str(exc)) from exc


@app.post("/v1/workspaces")
def create_workspace(payload: WorkspaceRequest):
    try:
        return workspace_registry().create(payload.name)
    except WorkspaceError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.patch("/v1/workspaces/{workspace_id}")
def rename_workspace(workspace_id: str, payload: WorkspaceRequest):
    try:
        return workspace_registry().rename(workspace_id, payload.name)
    except WorkspaceError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.post("/v1/workspaces/{workspace_id}/activate")
def activate_workspace(workspace_id: str):
    global store
    try:
        workspace = workspace_registry().activate(workspace_id)
        store = ProvenyxisStore(WorkspaceRegistry.database_path(workspace))
        os.environ["PROVENYXIS_DB_PATH"] = str(store.path)
        return {"workspace": workspace}
    except WorkspaceError as exc:
        raise HTTPException(404, str(exc)) from exc


@app.post("/v1/workspaces/{workspace_id}/primary")
def primary_workspace(workspace_id: str):
    try:
        return workspace_registry().set_primary(workspace_id)
    except WorkspaceError as exc:
        raise HTTPException(404, str(exc)) from exc


@app.delete("/v1/workspaces/{workspace_id}")
def delete_workspace(workspace_id: str, payload: WorkspaceDeleteRequest):
    global store
    registry = workspace_registry()
    was_active = any(item["id"] == workspace_id and item["active"] for item in registry.list())
    try:
        result = registry.delete(workspace_id, payload.confirmation)
        active = next(item for item in result["workspaces"] if item["active"])
        if was_active:
            store = ProvenyxisStore(WorkspaceRegistry.database_path(active))
            os.environ["PROVENYXIS_DB_PATH"] = str(store.path)
        return result
    except WorkspaceError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.post("/v1/projects")
def create_project(payload: ProjectRequest, request: Request):
    policy = access_policy(request, "restricted") if payload.department == "restricted" else access_policy(request)
    try:
        return store.create_project(payload.name, payload.department, policy)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except Exception as exc:
        raise HTTPException(409, "project already exists") from exc


@app.patch("/v1/projects/{project_name}")
def rename_project(project_name: str, payload: ProjectRenameRequest, request: Request):
    policy = access_policy(request)
    try:
        return store.rename_project(project_name, payload.new_name, policy)
    except ValueError as exc:
        raise HTTPException(404, str(exc)) from exc
    except Exception as exc:
        raise HTTPException(409, "project name already exists") from exc


@app.get("/v1/overview")
def overview(request: Request):
    """Return operational workspace data, kept separate from research metrics."""
    policy = access_policy(request)
    records = store.list_documents(policy)
    versions = sum(len(store.list_versions(document["document_id"])) for document in records)
    chunks = store.active_chunks(access_policy=policy)
    jobs = store.list_jobs()
    type_distribution: dict[str, int] = {}
    for document in records:
        type_distribution[document["document_type"]] = type_distribution.get(document["document_type"], 0) + 1
    recent_documents = sorted(
        records,
        key=lambda document: max(
            (version.get("created_at", "") for version in store.list_versions(document["document_id"])),
            default="",
        ),
        reverse=True,
    )[:5]
    return {
        "documents": len(records),
        "versions": versions,
        "active_chunks": len(chunks),
        "jobs": len(jobs),
        "failed_jobs": sum(job["status"] == "failed" for job in jobs),
        "processing_jobs": sum(job["status"] in {"processing", "queued", "retry"} for job in jobs),
        "document_types": type_distribution,
        "recent_documents": recent_documents,
        "refreshed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


@app.get("/v1/documents/{document_id}")
def document_detail(document_id: str, request: Request):
    policy = access_policy(request)
    document = store.get_document(document_id)
    if not document or (document["access_policy"] not in {"public", policy}):
        raise HTTPException(404, "document not found")
    return {**document, "versions": store.list_versions(document_id), "chunks": store.document_chunks(document_id, policy)}


@app.get("/v1/documents/{document_id}/versions")
def document_versions(document_id: str, request: Request):
    policy = access_policy(request)
    document = store.get_document(document_id)
    if not document or document["access_policy"] not in {"public", policy}:
        raise HTTPException(404, "document not found")
    return {"document_id": document_id, "versions": store.list_versions(document_id)}


@app.get("/v1/documents/{document_id}/extraction")
def document_extraction(document_id: str, request: Request):
    policy = access_policy(request)
    document = store.get_document(document_id)
    if not document or document["access_policy"] not in {"public", policy}:
        raise HTTPException(404, "document not found")
    return {"document_id": document_id, "chunks": store.document_chunks(document_id, policy)}


@app.patch("/v1/documents/{document_id}/classification")
def classify_document(document_id: str, payload: DocumentClassificationRequest, request: Request):
    policy = access_policy(request)
    try:
        return store.reclassify_document(document_id, payload.project, payload.department, policy)
    except ValueError as exc:
        raise HTTPException(404, str(exc)) from exc


@app.get("/v1/jobs")
def jobs(request: Request):
    access_policy(request)
    return {"jobs": store.list_jobs()}


@app.get("/v1/benchmarks")
def benchmarks(request: Request):
    access_policy(request)
    runtime = Path(os.getenv("PROVENYXIS_RUNTIME_DIR", "data/runtime"))
    artifacts = []
    patterns = ("*benchmark*.json", "*pretrained*.json", "specialized-evaluations*.json", "*lineage-audit*.json")
    paths = sorted({path for pattern in patterns for path in runtime.glob(pattern)})
    for path in paths:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        strategies = payload.get("strategies", {})
        summary = payload.get("summary", payload.get("metrics", {}))
        if strategies:
            summary = {name: {key: value for key, value in detail.items() if key in {"attempted", "completed", "failed", "blocked", "metrics"}} for name, detail in strategies.items()}
        artifacts.append({"name": path.name, "status": payload.get("status", "unknown"), "dataset": payload.get("dataset"), "cases": payload.get("cases", payload.get("cases_selected")), "elapsed_seconds": payload.get("elapsed_seconds"), "summary": summary, "path": path.name})
    return {"artifacts": artifacts, "mode": "artifact-viewer", "read_only": True, "message": "Only persisted evaluation artifacts are shown. Current-workspace evaluation is not started from this screen."}


@app.get("/v1/retrieval-capabilities")
def retrieval_capabilities(request: Request):
    access_policy(request)
    semantic_model = os.getenv("PROVENYXIS_SEMANTIC_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    reranker_model = os.getenv("PROVENYXIS_RERANKER_MODEL", "cross-encoder/ms-marco-MiniLM-L6-v2")
    semantic_configured = bool(local_model_path(semantic_model))
    reranker_configured = bool(local_model_path(reranker_model))
    return {
        "modes": {
            "bm25": {"available": True, "description": "Lexical term matching using BM25."},
            "dense": {"available": True, "description": "Deterministic local vector similarity."},
            "hybrid": {"available": True, "description": "BM25 plus dense ranking with reciprocal-rank fusion."},
            "semantic": {"available": semantic_configured, "description": f"Local embedding model {semantic_model} is {'ready' if semantic_configured else 'not installed'}; no document leaves this application."},
            "rerank": {"available": reranker_configured, "description": f"Local cross-encoder {reranker_model} is {'ready' if reranker_configured else 'not installed'}."},
        }
    }


@app.get("/v1/models")
def models(request: Request):
    """Report local model readiness without downloading or contacting a registry."""
    access_policy(request)
    semantic_model = os.getenv("PROVENYXIS_SEMANTIC_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    reranker_model = os.getenv("PROVENYXIS_RERANKER_MODEL", "cross-encoder/ms-marco-MiniLM-L6-v2")
    entries = []
    for purpose, model_id in (("semantic embeddings", semantic_model), ("cross-encoder reranking", reranker_model)):
        path = local_model_path(model_id)
        size = sum(item.stat().st_size for item in path.rglob("*") if item.is_file()) if path else None
        entries.append({"purpose": purpose, "model_id": model_id, "revision": path.name if path else None, "available": bool(path), "path": str(path) if path else None, "size_bytes": size, "offline_ready": bool(path)})
    return {"models": entries, "environment": model_environment(), "installation": "Models are user-managed and are never downloaded automatically."}


@app.get("/v1/jobs/{job_id}")
def job(job_id: str, request: Request):
    access_policy(request)
    result = store.get_job(job_id)
    if not result:
        raise HTTPException(404, "job not found")
    return result


@app.post("/v1/project/save")
def save_project(payload: ProjectFileRequest):
    filename = Path(payload.filename).name
    if not filename.lower().endswith(".pvp"):
        filename += ".pvp"
    destination = recovery_root() / filename
    try:
        path = create_snapshot(store.path, destination, active_workspace_name())
    except (ValueError, OSError) as exc:
        raise HTTPException(400, str(exc)) from exc
    return {"saved": True, "filename": path.name, "path": str(path), "workspace": active_workspace_name()}


@app.post("/v1/project/export")
def export_project(payload: ProjectFileRequest):
    filename = Path(payload.filename).name
    if not filename.lower().endswith(".pvp"):
        filename += ".pvp"
    destination = recovery_root() / filename
    try:
        path = create_snapshot(store.path, destination, active_workspace_name())
    except (ValueError, OSError) as exc:
        raise HTTPException(400, str(exc)) from exc
    return FileResponse(path, media_type="application/octet-stream", filename=path.name)


@app.get("/v1/project/recoveries")
def recoveries():
    return {"projects": [{"filename": path.name, "size_bytes": path.stat().st_size} for path in sorted(recovery_root().glob("*.pvp"))]}


def _replace_store_from_snapshot(database: bytes) -> None:
    global store
    target = store.path
    temporary = target.with_suffix(target.suffix + ".restore")
    temporary.write_bytes(database)
    temporary.replace(target)
    store = ProvenyxisStore(target)
    os.environ["PROVENYXIS_DB_PATH"] = str(target)


@app.post("/v1/project/open")
async def open_project(request: Request):
    payload = await request.body()
    try:
        snapshot = validate_snapshot(payload)
        current_backup = recovery_root() / f"before-open-{int(time.time())}.pvp"
        create_snapshot(store.path, current_backup, active_workspace_name())
        _replace_store_from_snapshot(snapshot["database"])
    except (ValueError, OSError, zipfile.BadZipFile) as exc:
        raise HTTPException(400, str(exc)) from exc
    return {"opened": True, "workspace": snapshot["manifest"].get("workspace_name", "Imported project")}


@app.post("/v1/project/recover/{filename}")
def recover_project(filename: str):
    candidate = (recovery_root() / Path(filename).name).resolve()
    if candidate.parent != recovery_root().resolve() or not candidate.is_file():
        raise HTTPException(404, "recovery project not found")
    try:
        snapshot = validate_snapshot(candidate.read_bytes())
        _replace_store_from_snapshot(snapshot["database"])
    except (ValueError, OSError, zipfile.BadZipFile) as exc:
        raise HTTPException(400, str(exc)) from exc
    return {"recovered": True, "workspace": snapshot["manifest"].get("workspace_name", "Recovered project")}


@app.get("/v1/evidence/{chunk_id}")
def evidence(chunk_id: str, request: Request):
    policy = access_policy(request)
    result = store.get_chunk(chunk_id, policy)
    if not result:
        raise HTTPException(404, "evidence not found")
    return result.as_dict()


@app.get("/metrics")
def metrics(request: Request):
    access_policy(request)
    return f"# HELP provenyxis_documents_total Indexed documents\n# TYPE provenyxis_documents_total gauge\nprovenyxis_documents_total {len(store.list_documents())}\n"


@app.post("/v1/finance/variance")
def finance_variance(payload: FinanceVarianceRequest, request: Request):
    access_policy(request)
    variance = payload.actual - payload.budget
    return {
        "budget": payload.budget,
        "actual": payload.actual,
        "variance": variance,
        "source_chunk_ids": payload.source_chunk_ids,
        "requires_human_review": True,
    }


@app.post("/v1/legal/compare")
def legal_compare(payload: LegalComparisonRequest, request: Request):
    access_policy(request)
    previous = set(payload.previous_text.splitlines())
    current = set(payload.current_text.splitlines())
    return {
        "added": sorted(current - previous),
        "removed": sorted(previous - current),
        "interpretation": "extracted text diff only; legal review required",
    }


@app.post("/v1/finance/analyze")
def finance_analyze(payload: FinanceAnalysisRequest, request: Request):
    policy = access_policy(request, payload.access_policy)
    return finance_analysis(store, payload.project, payload.department, policy)


@app.post("/v1/legal/analyze")
def legal_analyze(payload: LegalAnalysisRequest, request: Request):
    policy = access_policy(request, payload.access_policy)
    try:
        return legal_analysis(store, payload.document_id, payload.previous_version_id, payload.current_version_id, policy)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
