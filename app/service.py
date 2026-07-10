from __future__ import annotations

import io
import ipaddress
import json
import re
import shutil
import socket
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from dataclasses import dataclass
from datetime import date, datetime, timezone
from html import escape, unescape
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple


@dataclass(frozen=True)
class MasterResume:
    resume_id: str
    original_path: Path
    parsed_path: Path
    profile: Dict[str, Any]


@dataclass(frozen=True)
class Application:
    id: str
    path: Path


@dataclass(frozen=True)
class GeneratedArtifacts:
    resume_docx: Path
    cover_letter_docx: Path
    answers_path: Path
    email_path: Path


@dataclass(frozen=True)
class ExportedArtifacts:
    resume_pdf: Path
    cover_letter_pdf: Path


AnswerProvider = Callable[[Dict[str, Any], Dict[str, Any]], Optional[List[Dict[str, str]]]]
DetailsFetcher = Callable[[str], Optional[str]]


TECH_KEYWORDS = [
    "accessibility",
    "agile",
    "android",
    "angular",
    "ansible",
    "api",
    "aws",
    "azure",
    "backend",
    "browser automation",
    "c#",
    "c++",
    "chrome extension",
    "ci/cd",
    "cloud",
    "css",
    "django",
    "docker",
    "elasticsearch",
    "electron",
    "ethereum",
    "express",
    "fastapi",
    "firebase",
    "flask",
    "flutter",
    "frontend",
    "gcp",
    "git",
    "github actions",
    "golang",
    "graphql",
    "grpc",
    "html",
    "ios",
    "java",
    "javascript",
    "jest",
    "jwt",
    "kafka",
    "kotlin",
    "kubernetes",
    "lambda",
    "linux",
    "llm",
    "machine learning",
    "microservices",
    "mongodb",
    "mysql",
    "next.js",
    "node",
    "oauth",
    "php",
    "playwright",
    "postgres",
    "postgresql",
    "python",
    "rabbitmq",
    "rails",
    "react",
    "react native",
    "redis",
    "redux",
    "rest",
    "ruby",
    "rust",
    "scrum",
    "serverless",
    "solana",
    "spring",
    "sql",
    "sqlite",
    "stripe",
    "svelte",
    "swift",
    "tailwind",
    "terraform",
    "typescript",
    "ui",
    "ux",
    "vue",
    "web3",
    "webpack",
    "webrtc",
    "websocket",
]

AI_PHRASE_REPLACEMENTS = {
    "spearheaded": "led",
    "orchestrated": "coordinated",
    "leveraged": "used",
    "utilized": "used",
    "cutting-edge": "modern",
    "robust": "strong",
    "impactful": "effective",
    "in order to": "to",
    "due to the fact that": "because",
}

APPLICATION_STATUSES = {
    "wishlist",
    "ready_to_apply",
    "applied",
    "response_received",
    "interviewing",
    "offer",
    "rejected",
    "ghosted",
    "closed",
}
APPLICATION_RECORD_FIELDS = [
    "id",
    "company",
    "role",
    "status",
    "applicationUrl",
    "resumeUrl",
    "coverLetterUrl",
    "appliedDate",
    "nextFollowUpDate",
    "location",
    "salaryRange",
    "source",
    "notes",
    "createdAt",
    "updatedAt",
]


class JobApplicationService:
    def __init__(
        self,
        workspace: Path,
        today: Optional[date] = None,
        answer_provider: Optional[AnswerProvider] = None,
        details_fetcher: Optional[DetailsFetcher] = None,
    ) -> None:
        self.workspace = Path(workspace)
        self._fixed_today = today
        self.answer_provider = answer_provider
        self.details_fetcher = details_fetcher or _fetch_url_text

    @property
    def today(self) -> date:
        return self._fixed_today or date.today()

    def import_master_resume(self, filename: str, content: bytes) -> MasterResume:
        index = self._ensure_master_index()
        text = _extract_resume_text(filename, content)
        profile = self._parse_resume(filename, text)
        resume_id = self._unique_resume_id(filename, profile, index)

        resume_dir = self.workspace / "master" / "resumes" / resume_id
        resume_dir.mkdir(parents=True, exist_ok=True)

        extension = Path(filename).suffix.lower() or ".txt"
        original_path = resume_dir / f"resume.original{extension}"
        parsed_path = resume_dir / "resume.parsed.json"

        original_path.write_bytes(content)
        profile["resume_id"] = resume_id
        profile["original_filename"] = filename
        parsed_path.write_text(json.dumps(profile, indent=2), encoding="utf-8")

        existing = [item for item in index["resumes"] if item["id"] != resume_id]
        existing.append(
            {
                "id": resume_id,
                "filename": filename,
                "label": profile["label"],
                "focus": profile["focus"],
                "keywords": profile["keywords"],
                "path": str(parsed_path),
                "imported_at": self.today.isoformat(),
            }
        )
        index["resumes"] = existing
        index["default_resume_id"] = index.get("default_resume_id") or resume_id
        self._write_master_index(index)
        self._write_legacy_master_mirror(resume_id, original_path, parsed_path)

        return MasterResume(resume_id=resume_id, original_path=original_path, parsed_path=parsed_path, profile=profile)

    def master_resume_status(self) -> Dict[str, Any]:
        index = self._ensure_master_index()
        return {
            "has_resumes": bool(index["resumes"]),
            "default_resume_id": index.get("default_resume_id"),
            "resumes": index["resumes"],
        }

    def delete_master_resume(self, resume_id: str) -> Dict[str, Any]:
        index = self._ensure_master_index()
        remaining = [item for item in index["resumes"] if item["id"] != resume_id]
        if len(remaining) == len(index["resumes"]):
            raise KeyError(resume_id)
        shutil.rmtree(self.workspace / "master" / "resumes" / resume_id, ignore_errors=True)
        index["resumes"] = remaining
        if index.get("default_resume_id") == resume_id:
            index["default_resume_id"] = remaining[0]["id"] if remaining else None
        self._write_master_index(index)
        return self.master_resume_status()

    def set_default_resume(self, resume_id: str) -> Dict[str, Any]:
        index = self._ensure_master_index()
        if not any(item["id"] == resume_id for item in index["resumes"]):
            raise KeyError(resume_id)
        index["default_resume_id"] = resume_id
        self._write_master_index(index)
        return self.master_resume_status()

    def capture_job_page(self, payload: Dict[str, Any]) -> Application:
        payload = dict(payload)
        record_id = str(payload.pop("record_id", "") or "").strip()
        payload = self._enrich_job_payload(payload, allow_fetch=False)
        existing_record = self._capture_target_record(record_id, str(payload.get("url") or ""))
        existing = existing_record or {}
        company = str(payload.get("company") or existing.get("company") or "unknown-company")
        role = str(payload.get("role") or existing.get("role") or "unknown-role")
        if existing_record:
            application_id = str(existing_record["id"])
        else:
            company_slug = _slugify(company)
            role_slug = _slugify(role)
            application_id = f"{company_slug}/{self.today.isoformat()}-{role_slug}"
        application_path = self._application_path(application_id)
        application_path.mkdir(parents=True, exist_ok=True)

        selected_profile, match = self._select_resume_for_job(payload)
        page = dict(payload)
        page["application_id"] = application_id
        page["captured_at"] = self.today.isoformat()
        if selected_profile:
            page["selected_resume_id"] = selected_profile["resume_id"]
            page["selected_resume_label"] = selected_profile["label"]
        page["initial_match"] = match
        (application_path / "job-page.json").write_text(json.dumps(page, indent=2), encoding="utf-8")
        self.upsert_application_record(
            {
                "id": application_id,
                "company": company,
                "role": role,
                "status": str(existing.get("status") or "wishlist"),
                "applicationUrl": str(payload.get("url") or "") or str(existing.get("applicationUrl") or ""),
                "location": str(payload.get("location") or "") or str(existing.get("location") or ""),
                "salaryRange": str(payload.get("salaryRange") or "") or str(existing.get("salaryRange") or ""),
                "source": str(existing.get("source") or "") or "Chrome capture",
                "notes": str(payload.get("description") or "")[:1000] or str(existing.get("notes") or ""),
            }
        )

        return Application(id=application_id, path=application_path)

    def _capture_target_record(self, record_id: str, url: str) -> Optional[Dict[str, Any]]:
        if not record_id:
            return None

        def addressable(record: Dict[str, Any]) -> bool:
            return "/" in str(record.get("id") or "")

        records = self._load_application_records()
        for record in records:
            if record["id"] == record_id and addressable(record):
                return record
        normalized_url = url.strip()
        if normalized_url:
            for record in records:
                if (
                    str(record.get("applicationUrl") or "").strip() == normalized_url
                    and str(record.get("status") or "") == "wishlist"
                    and addressable(record)
                ):
                    return record
        return None

    def generate_application(self, application_id: str, template: str) -> GeneratedArtifacts:
        application_path = self._application_path(application_id)
        job_page = self._load_json(application_path / "job-page.json")
        profile = self._load_selected_profile(job_page)
        match = _analyze_match(profile, job_page)

        documents = _generate_documents_with_provider(self.answer_provider, job_page, profile, match, template)
        if documents:
            resume_text, cover_letter_text = (
                "\n".join(_clean_ai_phrases(line) for line in text.splitlines()) for text in documents
            )
        else:
            resume_text = _build_resume_text(profile, job_page, template, match)
            cover_letter_text = _build_cover_letter_text(profile, job_page, match)
        email_text = _generate_email_with_provider(self.answer_provider, job_page, profile, match)
        if not email_text:
            email_text = _build_email_text(profile, job_page, match)
        email_text = "\n".join(_clean_ai_phrases(line) for line in email_text.splitlines())

        resume_docx = application_path / "resume.docx"
        cover_letter_docx = application_path / "cover-letter.docx"
        resume_text_path = application_path / "resume.txt"
        cover_letter_text_path = application_path / "cover-letter.txt"
        match_report_path = application_path / "match-report.json"
        email_path = application_path / "email.txt"

        _write_docx(resume_docx, resume_text)
        _write_docx(cover_letter_docx, cover_letter_text)
        resume_text_path.write_text(resume_text, encoding="utf-8")
        cover_letter_text_path.write_text(cover_letter_text, encoding="utf-8")
        match_report_path.write_text(json.dumps(match, indent=2), encoding="utf-8")
        email_path.write_text(email_text, encoding="utf-8")
        answers_path = self.generate_answers(application_id)

        return GeneratedArtifacts(
            resume_docx=resume_docx,
            cover_letter_docx=cover_letter_docx,
            answers_path=answers_path,
            email_path=email_path,
        )

    def generate_answers(self, application_id: str) -> Path:
        application_path = self._application_path(application_id)
        job_page = self._load_json(application_path / "job-page.json")
        profile = self._load_selected_profile(job_page)
        answers = None
        if self.answer_provider is not None:
            answers = self.answer_provider(job_page, profile)
        if not answers:
            answers = _build_answers(job_page, profile)

        answers_path = application_path / "answers.json"
        answers_path.write_text(json.dumps(answers, indent=2), encoding="utf-8")
        return answers_path

    def export_pdf(self, application_id: str) -> ExportedArtifacts:
        application_path = self._application_path(application_id)
        resume_pdf = application_path / "resume.pdf"
        cover_letter_pdf = application_path / "cover-letter.pdf"
        resume_text = _read_text_or_default(application_path / "resume.txt", "Resume PDF export")
        cover_letter_text = _read_text_or_default(
            application_path / "cover-letter.txt",
            "Cover letter PDF export",
        )

        _write_simple_pdf(resume_pdf, resume_text)
        _write_simple_pdf(cover_letter_pdf, cover_letter_text)

        return ExportedArtifacts(resume_pdf=resume_pdf, cover_letter_pdf=cover_letter_pdf)

    def prepare_application_package(self, payload: Dict[str, Any], template: str = "ats-basic") -> Dict[str, Any]:
        application = self.capture_job_page(payload)
        generated = self.generate_application(application.id, template=template)
        exported = self.export_pdf(application.id)
        record = self.update_application_record(
            application.id,
            {
                "status": "ready_to_apply",
                "resumeUrl": str(exported.resume_pdf),
                "coverLetterUrl": str(exported.cover_letter_pdf),
            },
        )
        return {
            "application_id": application.id,
            "record": record,
            "artifacts": {
                "resume_docx": str(generated.resume_docx),
                "cover_letter_docx": str(generated.cover_letter_docx),
                "answers_path": str(generated.answers_path),
                "resume_pdf": str(exported.resume_pdf),
                "cover_letter_pdf": str(exported.cover_letter_pdf),
            },
        }

    def add_job_to_wishlist(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        application = self.capture_job_page(payload)
        record = self.get_application_record(application.id)
        return {
            "application_id": application.id,
            "record": record,
            "artifacts": {},
        }

    def prepare_existing_application_record(self, record_id: str, template: str = "ats-basic") -> Dict[str, Any]:
        record = self.get_application_record(record_id)
        application_path = self._application_path(record_id)
        application_path.mkdir(parents=True, exist_ok=True)
        job_page_path = application_path / "job-page.json"
        if job_page_path.exists():
            job_page = self._load_json(job_page_path)
        else:
            job_page = self._job_page_from_application_record(record)

        job_page["application_id"] = record_id
        job_page.setdefault("captured_at", record.get("createdAt") or self.today.isoformat())
        if not str(job_page.get("company") or "").strip():
            job_page["company"] = record["company"]
        if not str(job_page.get("role") or "").strip():
            job_page["role"] = record["role"]
        if not str(job_page.get("url") or "").strip():
            job_page["url"] = record["applicationUrl"]
        if not str(job_page.get("description") or "").strip():
            job_page["description"] = record["notes"]
        job_page.setdefault("fields", [])
        job_page.setdefault("questions", [])

        selected_profile, match = self._select_resume_for_job(job_page)
        if selected_profile:
            job_page["selected_resume_id"] = selected_profile["resume_id"]
            job_page["selected_resume_label"] = selected_profile["label"]
        job_page["initial_match"] = match
        job_page_path.write_text(json.dumps(job_page, indent=2), encoding="utf-8")

        generated = self.generate_application(record_id, template=template)
        exported = self.export_pdf(record_id)
        updated = self.update_application_record(
            record_id,
            {
                "status": "ready_to_apply",
                "resumeUrl": str(exported.resume_pdf),
                "coverLetterUrl": str(exported.cover_letter_pdf),
            },
        )
        return {
            "application_id": record_id,
            "record": updated,
            "artifacts": {
                "resume_docx": str(generated.resume_docx),
                "cover_letter_docx": str(generated.cover_letter_docx),
                "answers_path": str(generated.answers_path),
                "resume_pdf": str(exported.resume_pdf),
                "cover_letter_pdf": str(exported.cover_letter_pdf),
            },
        }

    def process_wishlist_records(self, template: str = "ats-basic") -> Dict[str, Any]:
        processed: List[Dict[str, Any]] = []
        skipped: List[Dict[str, str]] = []
        for record in self._load_application_records():
            if str(record.get("status") or "") != "wishlist":
                continue
            try:
                prepared = self.prepare_existing_application_record(record["id"], template=template)
            except ValueError as exc:
                skipped.append({"id": str(record.get("id") or ""), "reason": str(exc)})
                continue
            processed.append(prepared["record"])
        return {
            "processed_count": len(processed),
            "records": processed,
            "skipped": skipped,
        }

    def list_pending_wishlist_records(self) -> List[Dict[str, str]]:
        pending: List[Dict[str, str]] = []
        for record in self.list_application_records():
            if str(record.get("status") or "") != "wishlist":
                continue
            url = str(record.get("applicationUrl") or "").strip()
            if not url:
                continue
            pending.append({"id": str(record["id"]), "applicationUrl": url})
        return pending

    def list_templates(self) -> List[Dict[str, str]]:
        return [
            {
                "id": "ats-basic",
                "name": "ATS Basic",
                "description": "Simple headings and plain text for applicant tracking systems.",
            },
            {
                "id": "ats-compact",
                "name": "ATS Compact",
                "description": "A tighter one-page-friendly ATS layout.",
            },
        ]

    def list_application_records(self, filters: Optional[Dict[str, str]] = None) -> List[Dict[str, Any]]:
        records = self._load_application_records()
        filters = filters or {}
        query = str(filters.get("query") or "").strip().lower()
        company = str(filters.get("company") or "").strip().lower()
        role = str(filters.get("role") or "").strip().lower()
        status = str(filters.get("status") or "").strip()
        from_date = str(filters.get("fromDate") or "").strip()
        to_date = str(filters.get("toDate") or "").strip()

        def matches(record: Dict[str, Any]) -> bool:
            if query:
                haystack = " ".join(
                    str(record.get(field) or "")
                    for field in ["company", "role", "status", "applicationUrl", "resumeUrl", "coverLetterUrl", "source", "notes"]
                ).lower()
                if query not in haystack:
                    return False
            if company and company not in str(record.get("company") or "").lower():
                return False
            if role and role not in str(record.get("role") or "").lower():
                return False
            if status and status != str(record.get("status") or ""):
                return False
            applied_date = str(record.get("appliedDate") or "")
            if from_date and (not applied_date or applied_date < from_date):
                return False
            if to_date and (not applied_date or applied_date > to_date):
                return False
            return True

        return [record for record in records if matches(record)]

    def get_application_record(self, record_id: str) -> Dict[str, Any]:
        for record in self._load_application_records():
            if record["id"] == record_id:
                return record
        raise KeyError(record_id)

    def create_application_record(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        payload = self._enrich_job_payload(payload, allow_fetch=True)
        if self._should_prepare_wishlist_record(payload):
            prepared = self.prepare_application_package(
                self._job_page_from_application_record(payload),
                template=str(payload.get("template") or "ats-basic"),
            )
            return prepared["record"]

        records = self._load_application_records()
        record = self._normalize_application_record(payload, records=records)
        records.append(record)
        self._write_application_records(records)
        return record

    def upsert_application_record(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        record_id = str(payload.get("id") or "")
        records = self._load_application_records()
        if record_id:
            for index, existing in enumerate(records):
                if existing["id"] == record_id:
                    records[index] = self._normalize_application_record({**existing, **payload}, existing=existing, touch=True)
                    self._write_application_records(records)
                    return records[index]
        record = self._normalize_application_record(payload, records=records)
        records.append(record)
        self._write_application_records(records)
        return record

    def update_application_record(self, record_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        records = self._load_application_records()
        for index, existing in enumerate(records):
            if existing["id"] == record_id:
                updated = self._normalize_application_record({**existing, **payload, "id": record_id}, existing=existing, touch=True)
                records[index] = updated
                self._write_application_records(records)
                return updated
        raise KeyError(record_id)

    def delete_application_record(self, record_id: str) -> None:
        records = self._load_application_records()
        remaining = [record for record in records if record["id"] != record_id]
        if len(remaining) == len(records):
            raise KeyError(record_id)
        self._write_application_records(remaining)

    def replace_application_records(self, payload: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        records: List[Dict[str, Any]] = []
        for item in payload:
            records.append(self._normalize_application_record(item, records=records))
        self._write_application_records(records)
        return self._load_application_records()

    def get_application_artifacts(self, record_id: str) -> Dict[str, Any]:
        application_path = self._application_path(record_id)

        def workspace_url(name: str) -> str:
            path = application_path / name
            if not path.exists():
                return ""
            return f"/workspace/{path.relative_to(self.workspace).as_posix()}"

        def read_json_or_none(name: str) -> Any:
            path = application_path / name
            if not path.exists():
                return None
            return json.loads(path.read_text(encoding="utf-8"))

        def read_text_or_empty(name: str) -> str:
            path = application_path / name
            return path.read_text(encoding="utf-8") if path.exists() else ""

        return {
            "application_id": record_id,
            "match_report": read_json_or_none("match-report.json"),
            "answers": read_json_or_none("answers.json") or [],
            "previews": {
                "resume": read_text_or_empty("resume.txt"),
                "cover_letter": read_text_or_empty("cover-letter.txt"),
                "email": read_text_or_empty("email.txt"),
            },
            "documents": {
                "resume_docx": workspace_url("resume.docx"),
                "resume_pdf": workspace_url("resume.pdf"),
                "cover_letter_docx": workspace_url("cover-letter.docx"),
                "cover_letter_pdf": workspace_url("cover-letter.pdf"),
            },
        }

    def clear_workspace(self) -> Dict[str, str]:
        self.workspace.mkdir(parents=True, exist_ok=True)
        for child in self.workspace.iterdir():
            if child.is_dir() and not child.is_symlink():
                shutil.rmtree(child)
            else:
                child.unlink()
        return {"status": "cleared"}

    def _enrich_job_payload(self, payload: Dict[str, Any], allow_fetch: bool) -> Dict[str, Any]:
        enriched = dict(payload)
        description = _application_record_description(enriched)
        if allow_fetch and _missing_core_job_details(enriched, description):
            fetched = self.details_fetcher(str(enriched.get("applicationUrl") or enriched.get("url") or "").strip())
            if fetched:
                description = _join_description_parts(description, fetched)
                enriched["description"] = description
                if not str(enriched.get("notes") or "").strip():
                    enriched["notes"] = description

        details = _extract_company_details(description)
        for field in ["company", "role", "location", "salaryRange"]:
            value = details.get(field)
            if value and _should_fill_detail(field, str(enriched.get(field) or "")):
                enriched[field] = value

        if not str(enriched.get("source") or "").strip():
            source = _source_from_url(str(enriched.get("applicationUrl") or enriched.get("url") or ""))
            if source:
                enriched["source"] = source
        return enriched

    def _should_prepare_wishlist_record(self, payload: Dict[str, Any]) -> bool:
        status = str(payload.get("status") or "wishlist")
        if status != "wishlist":
            return False
        if str(payload.get("resumeUrl") or "").strip() or str(payload.get("coverLetterUrl") or "").strip():
            return False
        return bool(
            str(payload.get("company") or "").strip()
            and str(payload.get("role") or "").strip()
            and _application_record_description(payload)
        )

    def _job_page_from_application_record(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "url": str(payload.get("applicationUrl") or payload.get("url") or "").strip(),
            "company": str(payload.get("company") or "").strip(),
            "role": str(payload.get("role") or "").strip(),
            "description": _application_record_description(payload),
            "location": str(payload.get("location") or "").strip(),
            "salaryRange": str(payload.get("salaryRange") or "").strip(),
            "fields": [],
            "questions": [],
        }

    def _application_path(self, application_id: str) -> Path:
        parts = application_id.split("/", 1)
        if len(parts) != 2:
            raise ValueError("application_id must look like company-slug/date-role-slug")
        return self.workspace / "companies" / parts[0] / parts[1]

    def _load_json(self, path: Path) -> Dict[str, Any]:
        return json.loads(path.read_text(encoding="utf-8"))

    def _parse_resume(self, filename: str, text: str) -> Dict[str, Any]:
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        name = lines[0] if lines else "Unknown Candidate"
        keywords = _extract_keywords(text)
        focus = _infer_focus(filename, text, keywords)
        label = _label_for_resume(filename, focus)
        return {
            "name": name,
            "label": label,
            "focus": focus,
            "contact": _extract_contact(text),
            "summary": _clean_ai_phrases(_extract_summary(lines)),
            "raw_text": text,
            "keywords": keywords,
            "skills": keywords,
            "evidence": _evidence_lines(text, keywords),
        }

    def _load_selected_profile(self, job_page: Dict[str, Any]) -> Dict[str, Any]:
        resume_id = job_page.get("selected_resume_id")
        if isinstance(resume_id, str):
            profile = self._load_profile_by_id(resume_id)
            if profile:
                return profile

        profile, _match = self._select_resume_for_job(job_page)
        if profile:
            return profile

        legacy = self.workspace / "master" / "profile.json"
        if legacy.exists():
            return self._load_json(legacy)
        raise FileNotFoundError("No master resume has been imported")

    def _load_profile_by_id(self, resume_id: str) -> Optional[Dict[str, Any]]:
        profile_path = self.workspace / "master" / "resumes" / resume_id / "resume.parsed.json"
        if profile_path.exists():
            return self._load_json(profile_path)
        return None

    def _select_resume_for_job(self, job_page: Dict[str, Any]) -> Tuple[Optional[Dict[str, Any]], Dict[str, Any]]:
        index = self._ensure_master_index()
        best_profile = None
        best_match: Dict[str, Any] = {"match_percentage": 0.0, "matched_keywords": []}
        best_score = -1.0

        for item in index["resumes"]:
            profile = self._load_profile_by_id(item["id"])
            if not profile:
                continue
            match = _analyze_match(profile, job_page)
            score = float(match["match_percentage"])
            if _focus_matches_job(profile.get("focus", ""), job_page):
                score += 15.0
            if item["id"] == index.get("default_resume_id"):
                score += 5.0
            if score > best_score:
                best_score = score
                best_profile = profile
                best_match = match

        return best_profile, best_match

    def _ensure_master_index(self) -> Dict[str, Any]:
        index_path = self.workspace / "master" / "index.json"
        if index_path.exists():
            return self._load_json(index_path)

        index: Dict[str, Any] = {"default_resume_id": None, "resumes": []}
        legacy_profile = self.workspace / "master" / "profile.json"
        if legacy_profile.exists():
            profile = self._load_json(legacy_profile)
            resume_id = str(profile.get("resume_id") or _slugify(profile.get("label") or "master-resume"))
            profile["resume_id"] = resume_id
            profile.setdefault("label", _label_for_resume("master-resume", str(profile.get("focus") or "general")))
            profile.setdefault("focus", "general")
            profile.setdefault("keywords", profile.get("skills") or _extract_keywords(profile.get("raw_text", "")))
            resume_dir = self.workspace / "master" / "resumes" / resume_id
            resume_dir.mkdir(parents=True, exist_ok=True)
            parsed_path = resume_dir / "resume.parsed.json"
            parsed_path.write_text(json.dumps(profile, indent=2), encoding="utf-8")
            index["default_resume_id"] = resume_id
            index["resumes"].append(
                {
                    "id": resume_id,
                    "filename": profile.get("original_filename", "resume.original"),
                    "label": profile["label"],
                    "focus": profile["focus"],
                    "keywords": profile["keywords"],
                    "path": str(parsed_path),
                    "imported_at": self.today.isoformat(),
                }
            )
            self._write_master_index(index)
        return index

    def _write_master_index(self, index: Dict[str, Any]) -> None:
        master_dir = self.workspace / "master"
        master_dir.mkdir(parents=True, exist_ok=True)
        (master_dir / "index.json").write_text(json.dumps(index, indent=2), encoding="utf-8")

    def _write_legacy_master_mirror(self, resume_id: str, original_path: Path, parsed_path: Path) -> None:
        master_dir = self.workspace / "master"
        profile = self._load_json(parsed_path)
        (master_dir / "profile.json").write_text(json.dumps(profile, indent=2), encoding="utf-8")
        (master_dir / "resume.parsed.json").write_text(json.dumps(profile, indent=2), encoding="utf-8")
        legacy_original = master_dir / f"resume.original{original_path.suffix}"
        legacy_original.write_bytes(original_path.read_bytes())

    def _unique_resume_id(self, filename: str, profile: Dict[str, Any], index: Dict[str, Any]) -> str:
        base = _slugify(Path(filename).stem or profile.get("focus") or "resume")
        existing = {item["id"] for item in index["resumes"]}
        if base not in existing:
            return base
        counter = 2
        while f"{base}-{counter}" in existing:
            counter += 1
        return f"{base}-{counter}"

    def _application_records_path(self) -> Path:
        return self.workspace / "applications" / "index.json"

    def _load_application_records(self) -> List[Dict[str, Any]]:
        path = self._application_records_path()
        if not path.exists():
            return []
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            return []
        return [self._normalize_application_record(record) for record in data if isinstance(record, dict)]

    def _write_application_records(self, records: List[Dict[str, Any]]) -> None:
        path = self._application_records_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        sorted_records = sorted(records, key=lambda item: str(item.get("updatedAt") or ""), reverse=True)
        path.write_text(json.dumps(sorted_records, indent=2), encoding="utf-8")

    def _normalize_application_record(
        self,
        payload: Dict[str, Any],
        records: Optional[List[Dict[str, Any]]] = None,
        existing: Optional[Dict[str, Any]] = None,
        touch: bool = False,
    ) -> Dict[str, Any]:
        now = _timestamp()
        company = str(payload.get("company") or "").strip()
        role = str(payload.get("role") or "").strip()
        status = str(payload.get("status") or existing and existing.get("status") or "wishlist")
        if status not in APPLICATION_STATUSES:
            status = "wishlist"
        record_id = str(payload.get("id") or "").strip()
        if not record_id:
            record_id = self._unique_application_record_id(company, role, records or [])

        record = {
            "id": record_id,
            "company": company,
            "role": role,
            "status": status,
            "applicationUrl": str(payload.get("applicationUrl") or payload.get("url") or "").strip(),
            "resumeUrl": str(payload.get("resumeUrl") or "").strip(),
            "coverLetterUrl": str(payload.get("coverLetterUrl") or "").strip(),
            "appliedDate": str(payload.get("appliedDate") or "").strip(),
            "nextFollowUpDate": str(payload.get("nextFollowUpDate") or "").strip(),
            "location": str(payload.get("location") or "").strip(),
            "salaryRange": str(payload.get("salaryRange") or "").strip(),
            "source": str(payload.get("source") or "").strip(),
            "notes": str(payload.get("notes") or "").strip(),
            "createdAt": str(payload.get("createdAt") or existing and existing.get("createdAt") or now),
            "updatedAt": now if touch else str(payload.get("updatedAt") or existing and existing.get("updatedAt") or now),
        }
        return {field: record[field] for field in APPLICATION_RECORD_FIELDS}

    def _unique_application_record_id(self, company: str, role: str, records: List[Dict[str, Any]]) -> str:
        company_slug = _slugify(company or "application")
        role_slug = _slugify(role or "application")
        candidate = f"{company_slug}/{self.today.isoformat()}-{role_slug}"
        existing = {str(record.get("id") or "") for record in records}
        if candidate not in existing:
            return candidate
        counter = 2
        while f"{candidate}-{counter}" in existing:
            counter += 1
        return f"{candidate}-{counter}"


def _extract_resume_text(filename: str, content: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix == ".docx":
        extracted = _extract_docx_text(content)
        if extracted:
            return extracted
    if suffix == ".pdf":
        extracted = _extract_pdf_text(content)
        if extracted:
            return extracted
    return content.decode("utf-8", errors="ignore")


def _extract_docx_text(content: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            xml = archive.read("word/document.xml").decode("utf-8", errors="ignore")
    except (KeyError, zipfile.BadZipFile):
        return ""
    text = re.sub(r"<[^>]+>", "\n", xml)
    return _collapse_text(text)


def _extract_pdf_text(content: bytes) -> str:
    try:
        from pypdf import PdfReader  # type: ignore

        reader = PdfReader(io.BytesIO(content))
        pages = [page.extract_text() or "" for page in reader.pages]
        text = "\n".join(pages).strip()
        if text:
            return text
    except Exception:
        pass

    decoded = content.decode("latin-1", errors="ignore")
    chunks = re.findall(r"\(([^()]{3,})\)\s*Tj", decoded)
    return _collapse_text("\n".join(chunks))


def _collapse_text(text: str) -> str:
    return re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]+", " ", text)).strip()


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "unknown"


def _timestamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None).isoformat() + "Z"


def _application_record_description(payload: Dict[str, Any]) -> str:
    return str(payload.get("description") or payload.get("jobDescription") or payload.get("notes") or "").strip()


def _missing_core_job_details(payload: Dict[str, Any], description: str) -> bool:
    return not (
        str(payload.get("company") or "").strip()
        and str(payload.get("role") or "").strip()
        and description
    )


def _join_description_parts(primary: str, secondary: str) -> str:
    primary = primary.strip()
    secondary = secondary.strip()
    if primary and secondary and secondary not in primary:
        return f"{primary}\n\n{secondary}"
    return primary or secondary


def _extract_company_details(text: str) -> Dict[str, str]:
    patterns = {
        "company": [
            r"(?im)^\s*(?:company|employer|organization)\s*[:\-]\s*(.+?)\s*$",
        ],
        "role": [
            r"(?im)^\s*(?:role|job title|position|title)\s*[:\-]\s*(.+?)\s*$",
        ],
        "location": [
            r"(?im)^\s*(?:location|work location|job location)\s*[:\-]\s*(.+?)\s*$",
        ],
        "salaryRange": [
            r"(?im)^\s*(?:salary|salary range|compensation|pay range)\s*[:\-]\s*(.+?)\s*$",
        ],
    }
    details: Dict[str, str] = {}
    for field, field_patterns in patterns.items():
        for pattern in field_patterns:
            match = re.search(pattern, text)
            if match:
                value = _clean_detail_value(match.group(1))
                if value:
                    details[field] = value
                    break
    return details


def _clean_detail_value(value: str) -> str:
    cleaned = re.sub(r"\s+", " ", value).strip(" -:\t")
    return cleaned.rstrip(".")[:160]


def _should_fill_detail(field: str, existing: str) -> bool:
    value = existing.strip()
    if not value:
        return True
    lowered = value.lower()
    if lowered.startswith("unknown"):
        return True
    if field == "company" and "." in value and " " not in value:
        return True
    return False


def _source_from_url(url: str) -> str:
    parsed = urllib.parse.urlparse(url.strip())
    return (parsed.hostname or "").removeprefix("www.")


def _fetch_url_text(url: str) -> Optional[str]:
    if not _is_fetchable_url(url):
        return None

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "JobApplicationAssistant/0.1"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            content = response.read(200_000)
            charset = response.headers.get_content_charset() or "utf-8"
    except (OSError, urllib.error.URLError, ValueError):
        return None

    return _html_to_text(content.decode(charset, errors="ignore"))


def _is_fetchable_url(url: str) -> bool:
    parsed = urllib.parse.urlparse(url.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return False
    hostname = parsed.hostname.lower()
    if hostname in {"localhost", "0.0.0.0"} or hostname.endswith(".local"):
        return False
    try:
        address = ipaddress.ip_address(hostname)
    except ValueError:
        return _resolves_to_public_addresses_only(hostname)
    return _is_public_address(address)


def _resolves_to_public_addresses_only(hostname: str) -> bool:
    try:
        results = socket.getaddrinfo(hostname, None)
    except OSError:
        return False
    if not results:
        return False
    for result in results:
        try:
            address = ipaddress.ip_address(result[4][0])
        except ValueError:
            return False
        if not _is_public_address(address):
            return False
    return True


def _is_public_address(address: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return not (
        address.is_loopback
        or address.is_private
        or address.is_link_local
        or address.is_reserved
        or address.is_multicast
    )


def _html_to_text(value: str) -> str:
    without_scripts = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", value)
    with_breaks = re.sub(r"(?i)<br\s*/?>|</(?:p|div|li|h[1-6]|section|article)>", "\n", without_scripts)
    without_tags = re.sub(r"<[^>]+>", " ", with_breaks)
    return _collapse_text(unescape(without_tags))


def _extract_contact(text: str) -> Dict[str, Any]:
    email = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)
    phone = re.search(r"\+?\d{1,3}[\s.-]?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}", text)
    links = re.findall(
        r"(?:https?://)?(?:www\.)?(?:github\.com|linkedin\.com|gitlab\.com)/[\w./-]+",
        text,
        flags=re.IGNORECASE,
    )
    return {
        "email": email.group(0) if email else "",
        "phone": phone.group(0).strip() if phone else "",
        "links": links[:3],
    }


def _looks_like_contact(line: str) -> bool:
    lowered = line.lower()
    return bool(
        "@" in line
        or "|" in line
        or "http" in lowered
        or "github.com" in lowered
        or "linkedin.com" in lowered
        or re.search(r"\d{3}[\s.-]\d{4}", line)
    )


def _looks_like_heading(line: str) -> bool:
    return len(line.split()) <= 4 and not line.rstrip().endswith(".")


def _extract_summary(lines: List[str]) -> str:
    headings = {"summary", "profile", "about", "about me", "objective"}
    for index, line in enumerate(lines):
        if line.strip().rstrip(":").lower() in headings:
            collected = []
            for candidate in lines[index + 1 : index + 4]:
                if _looks_like_heading(candidate) or _looks_like_contact(candidate):
                    break
                collected.append(candidate)
            if collected:
                return " ".join(collected)
    for line in lines[1:8]:
        if _looks_like_contact(line) or _looks_like_heading(line):
            continue
        if len(line.split()) >= 8:
            return line
    return " ".join(lines[1:3])


def _label_for_resume(filename: str, focus: str) -> str:
    stem = Path(filename).stem.replace("-", " ").replace("_", " ").strip()
    if stem:
        return stem.title()
    return f"{focus.title()} Resume"


def _infer_focus(filename: str, text: str, keywords: List[str]) -> str:
    haystack = f"{filename} {text}".lower()
    scores = {
        "frontend": ["frontend", "react", "typescript", "javascript", "ui", "css", "html", "next.js"],
        "backend": ["backend", "python", "fastapi", "api", "docker", "postgres", "sql"],
        "devops": ["docker", "kubernetes", "linux", "ci/cd", "cloud", "aws", "azure"],
    }
    best_focus = "general"
    best_score = 0
    for focus, terms in scores.items():
        score = sum(1 for term in terms if term in haystack or term in keywords)
        if score > best_score:
            best_focus = focus
            best_score = score
    return best_focus


def _extract_keywords(text: str) -> List[str]:
    found = []
    for keyword in TECH_KEYWORDS:
        if _keyword_in_text(keyword, text):
            found.append(keyword)
    return found


def _extract_job_keywords(job_page: Dict[str, Any]) -> List[str]:
    text = " ".join(
        [
            str(job_page.get("role", "")),
            str(job_page.get("description", "")),
            " ".join(str(q) for q in job_page.get("questions", []) if q),
        ]
    )
    return _extract_keywords(text)


def _display_keyword(keyword: str, raw_text: str) -> str:
    escaped = re.escape(keyword.strip())
    match = re.search(rf"(?<!\w){escaped}(?!\w)", raw_text, flags=re.IGNORECASE)
    return match.group(0) if match else keyword


def _keyword_in_text(keyword: str, text: str) -> bool:
    escaped = re.escape(keyword.strip().lower())
    if not escaped:
        return False
    return bool(re.search(rf"(?<!\w){escaped}(?!\w)", text.lower()))


def _focus_matches_job(focus: str, job_page: Dict[str, Any]) -> bool:
    text = f"{job_page.get('role', '')} {job_page.get('description', '')}".lower()
    if focus == "frontend":
        return any(term in text for term in ["frontend", "react", "typescript", "ui"])
    if focus == "backend":
        return any(term in text for term in ["backend", "python", "fastapi", "api"])
    if focus == "devops":
        return any(term in text for term in ["devops", "docker", "kubernetes", "cloud"])
    return False


def _analyze_match(profile: Dict[str, Any], job_page: Dict[str, Any]) -> Dict[str, Any]:
    job_keywords = _extract_job_keywords(job_page)
    resume_text = str(profile.get("raw_text", ""))
    matched = [keyword for keyword in job_keywords if _keyword_in_text(keyword, resume_text)]
    missing = [keyword for keyword in job_keywords if keyword not in matched]
    total = len(job_keywords) or 1
    return {
        "selected_resume_id": profile.get("resume_id"),
        "selected_resume_label": profile.get("label"),
        "job_keywords": job_keywords,
        "matched_keywords": matched,
        "unsupported_keywords": missing,
        "match_percentage": round((len(matched) / total) * 100, 2) if job_keywords else 0.0,
    }


def _generate_documents_with_provider(
    answer_provider: Optional[AnswerProvider],
    job_page: Dict[str, Any],
    profile: Dict[str, Any],
    match: Dict[str, Any],
    template: str,
) -> Optional[Tuple[str, str]]:
    if answer_provider is None:
        return None
    generator = getattr(answer_provider, "generate_application_documents", None)
    if not callable(generator):
        return None
    try:
        documents = generator(job_page, profile, match, template)
    except Exception:
        return None
    if not isinstance(documents, dict):
        return None
    resume = str(documents.get("resume") or "").strip()
    cover_letter = str(documents.get("cover_letter") or documents.get("coverLetter") or "").strip()
    if not resume or not cover_letter:
        return None
    return resume, cover_letter


def _build_resume_text(
    profile: Dict[str, Any],
    job_page: Dict[str, Any],
    template: str,
    match: Dict[str, Any],
) -> str:
    name = str(profile.get("name", "Candidate"))
    role = str(job_page.get("role", "Target role"))
    company = str(job_page.get("company", "the company"))
    contact = profile.get("contact") or {}
    contact_bits = [
        str(part)
        for part in [contact.get("email"), contact.get("phone"), *(contact.get("links") or [])]
        if part
    ]
    matched = match.get("matched_keywords") or []
    profile_skills = profile.get("skills") or profile.get("keywords") or []
    raw_text = str(profile.get("raw_text") or "")
    skills = [_display_keyword(k, raw_text) for k in dict.fromkeys([*matched, *profile_skills])]
    evidence_limit = 4 if template == "ats-compact" else 6
    evidence = _best_evidence(profile, matched, limit=evidence_limit)
    summary = str(profile.get("summary") or "").strip()
    if not summary:
        summary = f"{profile.get('focus', 'general').title()} engineer with experience in {', '.join(skills[:5])}."
    summary = _clean_ai_phrases(f"{summary} Targeting the {role} role at {company}.")

    lines = [name, role]
    if contact_bits:
        lines.append(" | ".join(contact_bits))
    lines.extend(
        [
            "",
            "Summary",
            summary,
            "",
            "Core Skills",
            ", ".join(skills) if skills else "Review saved master resume skills.",
            "",
            "Experience Highlights",
        ]
    )
    lines.extend(f"- {_clean_ai_phrases(line)}" for line in evidence)
    return "\n".join(lines)


def _build_cover_letter_text(
    profile: Dict[str, Any],
    job_page: Dict[str, Any],
    match: Dict[str, Any],
) -> str:
    name = str(profile.get("name", "Candidate"))
    company = str(job_page.get("company", "the company"))
    role = str(job_page.get("role", "the role"))
    matched = match.get("matched_keywords") or []
    evidence = _best_evidence(profile, matched, limit=2)
    raw_text = str(profile.get("raw_text") or "")
    skill_sentence = (
        ", ".join(_display_keyword(k, raw_text) for k in matched[:4])
        if matched
        else str(profile.get("summary") or "my saved experience")
    )

    proof_lines = [_clean_ai_phrases(str(line).rstrip(".")) for line in evidence]
    if proof_lines:
        proof_paragraph = "Two examples from my work: " if len(proof_lines) > 1 else "One example from my work: "
        proof_paragraph += ". ".join(proof_lines) + "."
    else:
        proof_paragraph = str(profile.get("summary") or "My saved resume covers the relevant background.")

    body = (
        f"Dear {company} hiring team,\n\n"
        f"I am applying for the {role} role. My hands-on experience with {skill_sentence} "
        "matches what the posting asks for.\n\n"
        f"{proof_paragraph}\n\n"
        f"I work end to end, from design through deployment, and I would welcome the chance to bring "
        f"that to {company}.\n\n"
        "Sincerely,\n"
        f"{name}"
    )
    return "\n".join(_clean_ai_phrases(paragraph) for paragraph in body.split("\n"))


def _generate_email_with_provider(
    answer_provider: Optional[AnswerProvider],
    job_page: Dict[str, Any],
    profile: Dict[str, Any],
    match: Dict[str, Any],
) -> Optional[str]:
    if answer_provider is None:
        return None
    generator = getattr(answer_provider, "generate_application_email", None)
    if not callable(generator):
        return None
    try:
        email = generator(job_page, profile, match)
    except Exception:
        return None
    if not isinstance(email, str) or not email.strip():
        return None
    return email.strip()


def _build_email_text(
    profile: Dict[str, Any],
    job_page: Dict[str, Any],
    match: Dict[str, Any],
) -> str:
    name = str(profile.get("name", "Candidate"))
    company = str(job_page.get("company", "the company"))
    role = str(job_page.get("role", "the role"))
    matched = [str(keyword) for keyword in (match.get("matched_keywords") or [])]
    raw_text = str(profile.get("raw_text") or "")
    top_keywords = [_display_keyword(keyword, raw_text) for keyword in matched[:3]]
    contact = profile.get("contact") or {}
    contact_bits = [
        str(part)
        for part in [contact.get("email"), contact.get("phone"), *(contact.get("links") or [])]
        if part
    ]

    if top_keywords:
        evidence_sentence = (
            f"My background includes hands-on work with {', '.join(top_keywords)}, "
            "which lines up with what the posting asks for."
        )
    else:
        evidence_sentence = str(profile.get("summary") or "My saved resume covers the relevant background.")

    lines = [
        f"Subject: Application for {role} - {name}",
        "",
        f"Dear {company} hiring team,",
        "",
        f"I would like to apply for the {role} position at {company}.",
        "",
        evidence_sentence,
        "",
        "My tailored resume and cover letter are attached. "
        "I would welcome the chance to discuss the role further.",
        "",
        "Best regards,",
        name,
    ]
    lines.extend(contact_bits)
    return "\n".join(lines)


def _build_answers(job_page: Dict[str, Any], profile: Dict[str, Any]) -> List[Dict[str, str]]:
    answers = []
    fields = job_page.get("fields") or []
    match = _analyze_match(profile, job_page)
    for field in fields:
        selector = str(field.get("selector") or "")
        label = str(field.get("label") or field.get("name") or "Application question")
        answer = _answer_for_field(label, job_page, profile, match)
        if not answer:
            continue
        answers.append(
            {
                "selector": selector,
                "field_id": selector.lstrip("#.") or _slugify(label),
                "label": label,
                "answer": answer,
            }
        )
    return answers


def _answer_for_field(
    label: str,
    job_page: Dict[str, Any],
    profile: Dict[str, Any],
    match: Dict[str, Any],
) -> str:
    lowered = label.lower()
    name = str(profile.get("name", "")).strip()
    contact = profile.get("contact") or {}
    links = [str(link) for link in contact.get("links") or []]

    if "email" in lowered:
        return str(contact.get("email") or "")
    if "phone" in lowered:
        return str(contact.get("phone") or "")
    if "linkedin" in lowered:
        return next((link for link in links if "linkedin" in link.lower()), "")
    if any(term in lowered for term in ["github", "portfolio", "website", "personal site"]):
        return next((link for link in links if "linkedin" not in link.lower()), "")
    if "first name" in lowered:
        return name.split()[0] if name else ""
    if "last name" in lowered:
        return name.split()[-1] if name else ""
    if re.search(r"\b(full )?name\b", lowered) and "company" not in lowered:
        return name
    if any(term in lowered for term in ["salary", "compensation", "pay expectation"]):
        return "Open to discussing compensation for this role."

    company = str(job_page.get("company", "your company"))
    role = str(job_page.get("role", "this role"))
    label_keywords = _extract_keywords(label)
    matched = match.get("matched_keywords") or []
    evidence = _best_evidence(profile, label_keywords or matched, limit=2)
    proof = ". ".join(str(line).rstrip(".") for line in evidence)
    proof = proof or str(profile.get("summary") or "My saved resume covers the relevant background")
    skills = ", ".join((label_keywords or matched or profile.get("skills") or [])[:4])

    if label_keywords:
        return _clean_ai_phrases(f"Direct experience with {skills}: {proof}.")
    return _clean_ai_phrases(
        f"I am interested in {company}'s {role} role because it connects with my experience"
        f"{' in ' + skills if skills else ''}. {proof}."
    )


def _evidence_lines(text: str, keywords: List[str]) -> List[str]:
    lines = [line.strip(" -\t") for line in re.split(r"[\n\r]+", text) if line.strip()]
    # ponytail: >=4 commas means a skills list, not an accomplishment sentence
    lines = [line for line in lines if not _looks_like_contact(line) and line.count(",") < 4]
    if not lines:
        lines = [part.strip() for part in re.split(r"(?<=[.!?])\s+", text) if part.strip()]
    scored = []
    for line in lines:
        score = sum(1 for keyword in keywords if _keyword_in_text(keyword, line))
        if score:
            scored.append((score, line))
    scored.sort(key=lambda item: item[0], reverse=True)
    selected = [line for _score, line in scored[:5]]
    if selected:
        return selected
    return lines[1:6] if len(lines) > 1 else lines[:5]


def _best_evidence(profile: Dict[str, Any], keywords: List[str], limit: int = 4) -> List[str]:
    evidence = profile.get("evidence")
    if isinstance(evidence, list) and evidence:
        if keywords:
            matched = [
                str(line)
                for line in evidence
                if any(_keyword_in_text(keyword, str(line)) for keyword in keywords)
            ]
            if matched:
                return matched[:limit]
        return [str(line) for line in evidence[:limit]]
    return _evidence_lines(str(profile.get("raw_text", "")), keywords)[:limit]


def _clean_ai_phrases(text: str) -> str:
    cleaned = text
    for phrase, replacement in AI_PHRASE_REPLACEMENTS.items():
        cleaned = re.sub(re.escape(phrase), replacement, cleaned, flags=re.IGNORECASE)
    cleaned = cleaned.replace("\u2014", ", ")
    return re.sub(r"\s+", " ", cleaned).strip()


def _write_docx(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    paragraphs = "".join(f"<w:p><w:r><w:t>{escape(line)}</w:t></w:r></w:p>" for line in text.splitlines())
    document = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{paragraphs}</w:body>"
        "</w:document>"
    )
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            "</Types>",
        )
        archive.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
            'Target="word/document.xml"/>'
            "</Relationships>",
        )
        archive.writestr("word/document.xml", document)


def _read_text_or_default(path: Path, default: str) -> str:
    if path.exists():
        return path.read_text(encoding="utf-8")
    return default


def _write_simple_pdf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [line for line in text.splitlines() if line.strip()][:42]
    if not lines:
        lines = ["Generated document"]
    stream_lines = ["BT /F1 11 Tf 72 740 Td 14 TL"]
    for line in lines:
        safe_line = _pdf_safe_text(line[:100]).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        stream_lines.append(f"({safe_line}) Tj T*")
    stream_lines.append("ET")
    stream = "\n".join(stream_lines)
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream",
    ]

    output = "%PDF-1.4\n"
    offsets = [0]
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(output.encode("latin-1")))
        output += f"{index} 0 obj\n{obj}\nendobj\n"
    xref_position = len(output.encode("latin-1"))
    output += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n"
    for offset in offsets[1:]:
        output += f"{offset:010d} 00000 n \n"
    output += f"trailer\n<< /Root 1 0 R /Size {len(objects) + 1} >>\nstartxref\n{xref_position}\n%%EOF\n"
    path.write_bytes(output.encode("latin-1"))


def _pdf_safe_text(text: str) -> str:
    replacements = {
        "\u2022": "-",
        "\u25cf": "-",
        "\u2013": "-",
        "\u2014": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\xa0": " ",
    }
    safe = text
    for source, replacement in replacements.items():
        safe = safe.replace(source, replacement)
    return safe.encode("latin-1", errors="replace").decode("latin-1")
