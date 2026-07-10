from __future__ import annotations

import json
import os
from pathlib import Path
from threading import Lock, Thread
from typing import Any, Dict

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.ollama import OllamaAnswerProvider
from app.service import JobApplicationService


WORKSPACE = Path(os.environ.get("JOB_WORKSPACE", "/workspace"))
STATIC_DIR = Path(__file__).resolve().parent / "static"


def create_app() -> FastAPI:
    answer_provider = OllamaAnswerProvider()
    service = JobApplicationService(WORKSPACE, answer_provider=answer_provider)
    workflow_lock = Lock()
    workflow_state: Dict[str, Any] = {
        "running": False,
        "last_result": None,
        "last_error": "",
    }
    api = FastAPI(title="Job Application Assistant", version="0.1.0")
    api.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @api.get("/health")
    def health() -> Dict[str, str]:
        return {"status": "ok"}

    @api.get("/api/doctor/ai")
    def ai_doctor() -> Dict[str, Any]:
        return answer_provider.doctor_check()

    @api.get("/", include_in_schema=False)
    def dashboard() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @api.get("/static/{filename}", include_in_schema=False)
    def static_asset(filename: str) -> FileResponse:
        safe_name = Path(filename).name
        path = STATIC_DIR / safe_name
        if not path.exists():
            raise HTTPException(status_code=404, detail="asset not found")
        return FileResponse(path)

    @api.get("/workspace/{workspace_path:path}", include_in_schema=False)
    def workspace_file(workspace_path: str) -> FileResponse:
        path = _safe_workspace_file_path(workspace_path)
        if not path.is_file():
            raise HTTPException(status_code=404, detail="document not found")
        return FileResponse(path)

    @api.get("/api/templates")
    def templates() -> Dict[str, Any]:
        return {"templates": service.list_templates()}

    @api.get("/api/master-resume/status")
    def master_resume_status() -> Dict[str, Any]:
        return service.master_resume_status()

    @api.post("/api/master-resume/import")
    async def import_master_resume(file: UploadFile = File(...)) -> Dict[str, Any]:
        content = await file.read()
        master = service.import_master_resume(file.filename or "resume.pdf", content)
        return {
            "original_path": str(master.original_path),
            "parsed_path": str(master.parsed_path),
            "profile": master.profile,
        }

    @api.delete("/api/master-resume/{resume_id}")
    def delete_master_resume(resume_id: str) -> Dict[str, Any]:
        try:
            return service.delete_master_resume(resume_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="resume not found") from exc

    @api.post("/api/master-resume/default")
    def set_default_resume(payload: Dict[str, Any]) -> Dict[str, Any]:
        try:
            return service.set_default_resume(str(payload.get("resume_id") or ""))
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="resume not found") from exc

    @api.post("/api/job-pages/capture")
    def capture_job_page(payload: Dict[str, Any]) -> Dict[str, Any]:
        application = service.capture_job_page(payload)
        page = json.loads((application.path / "job-page.json").read_text(encoding="utf-8"))
        return {
            "application_id": application.id,
            "path": str(application.path),
            "selected_resume_id": page.get("selected_resume_id"),
            "selected_resume_label": page.get("selected_resume_label"),
            "initial_match": page.get("initial_match"),
        }

    @api.get("/api/tracker/applications")
    def list_tracker_applications(
        query: str = "",
        company: str = "",
        role: str = "",
        status: str = "",
        fromDate: str = Query(default=""),
        toDate: str = Query(default=""),
    ) -> Dict[str, Any]:
        return {
            "applications": service.list_application_records(
                {
                    "query": query,
                    "company": company,
                    "role": role,
                    "status": status,
                    "fromDate": fromDate,
                    "toDate": toDate,
                }
            )
        }

    @api.post("/api/tracker/applications")
    def create_tracker_application(payload: Dict[str, Any]) -> Dict[str, Any]:
        try:
            return service.create_application_record(payload)
        except FileNotFoundError as exc:
            raise HTTPException(
                status_code=400,
                detail="Import a master resume before preparing an application package",
            ) from exc

    @api.get("/api/tracker/applications/export")
    def export_tracker_applications() -> Dict[str, Any]:
        return {"applications": service.list_application_records()}

    @api.post("/api/tracker/applications/import")
    def import_tracker_applications(payload: Dict[str, Any]) -> Dict[str, Any]:
        applications = payload.get("applications")
        if not isinstance(applications, list):
            raise HTTPException(status_code=400, detail="applications must be a list")
        records = service.replace_application_records([item for item in applications if isinstance(item, dict)])
        return {"applications": records}

    @api.delete("/api/workspace")
    def clear_workspace() -> Dict[str, str]:
        with workflow_lock:
            workflow_state["last_result"] = None
            workflow_state["last_error"] = ""
        return service.clear_workspace()

    @api.get("/api/tracker/applications/{record_id:path}/artifacts")
    def get_tracker_application_artifacts(record_id: str) -> Dict[str, Any]:
        try:
            service.get_application_record(record_id)
            return service.get_application_artifacts(record_id)
        except (KeyError, ValueError) as exc:
            raise HTTPException(status_code=404, detail="application not found") from exc

    @api.get("/api/tracker/applications/{record_id:path}")
    def get_tracker_application(record_id: str) -> Dict[str, Any]:
        try:
            return service.get_application_record(record_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="application not found") from exc

    @api.put("/api/tracker/applications/{record_id:path}")
    def update_tracker_application(record_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        try:
            return service.update_application_record(record_id, payload)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="application not found") from exc

    @api.delete("/api/tracker/applications/{record_id:path}")
    def delete_tracker_application(record_id: str) -> Dict[str, str]:
        try:
            service.delete_application_record(record_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="application not found") from exc
        return {"status": "deleted"}

    @api.post("/api/application-workflows/wishlist")
    def add_job_to_wishlist(payload: Dict[str, Any]) -> Dict[str, Any]:
        page = payload.get("page") if isinstance(payload.get("page"), dict) else payload
        try:
            return service.add_job_to_wishlist(page)
        except FileNotFoundError as exc:
            raise HTTPException(
                status_code=400,
                detail="Import a master resume before capturing a job",
            ) from exc

    @api.get("/api/application-workflows/wishlist-pending")
    def wishlist_pending() -> Dict[str, Any]:
        return {"records": service.list_pending_wishlist_records()}

    @api.post("/api/application-workflows/process-wishlist")
    def process_wishlist(payload: Dict[str, Any] | None = None) -> Dict[str, Any]:
        template = str((payload or {}).get("template") or "ats-basic")
        with workflow_lock:
            if workflow_state["running"]:
                return {
                    "status": "running",
                    "processed_count": 0,
                    "records": [],
                    "skipped": [],
                    "last_result": workflow_state["last_result"],
                    "last_error": workflow_state["last_error"],
                }
            workflow_state["running"] = True
            workflow_state["last_error"] = ""

        def run_processor() -> None:
            try:
                result = service.process_wishlist_records(template=template)
                with workflow_lock:
                    workflow_state["last_result"] = result
            except FileNotFoundError:
                with workflow_lock:
                    workflow_state["last_error"] = "Import a master resume before preparing application packages"
            except Exception as exc:
                with workflow_lock:
                    workflow_state["last_error"] = str(exc) or "Wishlist processing failed"
            finally:
                with workflow_lock:
                    workflow_state["running"] = False

        Thread(target=run_processor, daemon=True).start()
        return {
            "status": "started",
            "processed_count": 0,
            "records": [],
            "skipped": [],
            "last_result": workflow_state["last_result"],
            "last_error": workflow_state["last_error"],
        }

    @api.get("/api/application-workflows/process-wishlist")
    def process_wishlist_status() -> Dict[str, Any]:
        with workflow_lock:
            return {
                "status": "running" if workflow_state["running"] else "idle",
                "last_result": workflow_state["last_result"],
                "last_error": workflow_state["last_error"],
            }

    @api.post("/api/applications/generate")
    def generate_application(payload: Dict[str, Any]) -> Dict[str, str]:
        application_id = _require_application_id(payload)
        template = str(payload.get("template") or "ats-basic")
        generated = service.generate_application(application_id, template=template)
        return {
            "resume_docx": str(generated.resume_docx),
            "cover_letter_docx": str(generated.cover_letter_docx),
            "answers_path": str(generated.answers_path),
        }

    @api.post("/api/applications/answers")
    def answers(payload: Dict[str, Any]) -> Dict[str, Any]:
        application_id = _require_application_id(payload)
        answers_path = service.generate_answers(application_id)
        return {"answers_path": str(answers_path), "answers": _read_json_file(answers_path)}

    @api.post("/api/applications/export-pdf")
    def export_pdf(payload: Dict[str, Any]) -> Dict[str, str]:
        application_id = _require_application_id(payload)
        exported = service.export_pdf(application_id)
        return {
            "resume_pdf": str(exported.resume_pdf),
            "cover_letter_pdf": str(exported.cover_letter_pdf),
        }

    return api


def _require_application_id(payload: Dict[str, Any]) -> str:
    application_id = payload.get("application_id")
    if not isinstance(application_id, str) or not application_id:
        raise HTTPException(status_code=400, detail="application_id is required")
    return application_id


def _safe_workspace_file_path(workspace_path: str) -> Path:
    workspace_root = WORKSPACE.resolve()
    requested_path = (workspace_root / workspace_path).resolve()
    try:
        requested_path.relative_to(workspace_root)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="document not found") from exc
    return requested_path


def _read_json_file(path: Path) -> Any:
    import json

    return json.loads(path.read_text(encoding="utf-8"))


app = create_app()
