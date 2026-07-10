from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional


class OllamaAnswerProvider:
    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
    ) -> None:
        self.base_url = _normalize_base_url(base_url or os.environ.get("OLLAMA_BASE_URL") or "")
        self.model = model or os.environ.get("OLLAMA_MODEL") or "glm-5.1:cloud"
        self.api_key = api_key or os.environ.get("OLLAMA_API_KEY") or ""

    def __call__(
        self,
        job_page: Dict[str, Any],
        profile: Dict[str, Any],
    ) -> Optional[List[Dict[str, str]]]:
        if not self.base_url:
            return None

        fields = job_page.get("fields") or []
        if not fields:
            return []

        prompt = _build_application_answers_prompt(job_page, profile)
        body = json.dumps(
            {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "format": "json",
            }
        ).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        request = urllib.request.Request(
            f"{self.base_url}/api/generate",
            data=body,
            headers=headers,
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except (OSError, urllib.error.URLError, json.JSONDecodeError):
            return None

        text = payload.get("response")
        if not isinstance(text, str):
            return None

        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            return None

        if not isinstance(parsed, list):
            return None
        return [item for item in parsed if isinstance(item, dict)]

    def generate_application_documents(
        self,
        job_page: Dict[str, Any],
        profile: Dict[str, Any],
        match: Dict[str, Any],
        template: str,
    ) -> Optional[Dict[str, str]]:
        if not self.base_url:
            return None

        prompt = _build_application_documents_prompt(job_page, profile, match, template)
        body = json.dumps(
            {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "format": "json",
            }
        ).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        request = urllib.request.Request(
            f"{self.base_url}/api/generate",
            data=body,
            headers=headers,
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except (OSError, urllib.error.URLError, json.JSONDecodeError):
            return None

        text = payload.get("response")
        if not isinstance(text, str):
            return None

        parsed = _parse_json_text(text)
        if not isinstance(parsed, dict):
            return None

        resume = str(parsed.get("resume") or "").strip()
        cover_letter = str(parsed.get("cover_letter") or parsed.get("coverLetter") or "").strip()
        if not resume or not cover_letter:
            return None
        return {"resume": resume, "cover_letter": cover_letter}

    def generate_application_email(
        self,
        job_page: Dict[str, Any],
        profile: Dict[str, Any],
        match: Dict[str, Any],
    ) -> Optional[str]:
        if not self.base_url:
            return None

        prompt = _build_application_email_prompt(job_page, profile, match)
        body = json.dumps(
            {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
            }
        ).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        request = urllib.request.Request(
            f"{self.base_url}/api/generate",
            data=body,
            headers=headers,
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except (OSError, urllib.error.URLError, json.JSONDecodeError):
            return None

        text = payload.get("response")
        if not isinstance(text, str) or not text.strip():
            return None
        return text.strip()

    def doctor_check(self) -> Dict[str, Any]:
        if not self.base_url:
            return {
                "status": "error",
                "configured": False,
                "base_url": "",
                "model": self.model,
                "message": "OLLAMA_BASE_URL is not configured",
            }

        body = json.dumps(
            {
                "model": self.model,
                "prompt": "Reply with OK.",
                "stream": False,
            }
        ).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        request = urllib.request.Request(
            f"{self.base_url}/api/generate",
            data=body,
            headers=headers,
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace").strip()
            return {
                "status": "error",
                "configured": True,
                "base_url": self.base_url,
                "model": self.model,
                "message": f"HTTP {exc.code}: {body or exc.reason}",
            }
        except (OSError, urllib.error.URLError, json.JSONDecodeError) as exc:
            return {
                "status": "error",
                "configured": True,
                "base_url": self.base_url,
                "model": self.model,
                "message": str(exc) or "AI provider did not respond",
            }

        if not isinstance(payload.get("response"), str):
            return {
                "status": "error",
                "configured": True,
                "base_url": self.base_url,
                "model": self.model,
                "message": "AI provider returned an unexpected response",
            }

        return {
            "status": "ok",
            "configured": True,
            "base_url": self.base_url,
            "model": self.model,
            "message": "AI provider responded",
        }


def _normalize_base_url(base_url: str) -> str:
    base = base_url.strip().rstrip("/")
    if base.endswith("/api"):
        base = base[: -len("/api")]
    return base


TRUTHFULNESS_RULES = (
    "CRITICAL TRUTHFULNESS RULES - NEVER VIOLATE:\n"
    "1. Do not add skills, tools, certifications, employers, schools, metrics, or achievements absent from the resume profile.\n"
    "2. Do not upgrade seniority, change dates, extend timelines, or imply experience the candidate did not provide.\n"
    "3. Rephrase existing evidence toward the job description. Do not invent responsibilities or outcomes.\n"
    "4. Only mention job-company details, products, and requirements when they appear in the job page.\n"
    "5. Preserve factual accuracy and keep every existing skill, certification, language, and award available for relevance.\n"
    "6. Do not use em dash characters.\n"
)


def _build_application_answers_prompt(
    job_page: Dict[str, Any],
    profile: Dict[str, Any],
) -> str:
    sanitized_job_page = _sanitize_prompt_payload(job_page)
    sanitized_profile = _sanitize_prompt_payload(profile)
    return (
        "Use the Resume Matcher approach to draft high-signal job application field answers.\n"
        "Return ONLY a JSON array. Each item must use this exact shape:\n"
        '[{"selector": "#field", "field_id": "field", "label": "question text", "answer": "final answer"}]\n\n'
        f"{TRUTHFULNESS_RULES}\n"
        "Answer quality rules:\n"
        "- Write each response to directly answer the field label instead of a generic cover-letter paragraph.\n"
        "- Keep each answer 60-120 words unless the field clearly asks for something shorter.\n"
        "- Use 1-2 concrete resume evidence points that directly match the question or job requirement.\n"
        "- If asked why this company or role, reference one specific detail from the job page and connect it to supported resume evidence.\n"
        "- If the resume does not support a requested claim, say the closest truthful fit without adding unsupported skills.\n"
        "- Output valid JSON only: no markdown, no comments, no surrounding prose.\n\n"
        f"Resume profile:\n{json.dumps(sanitized_profile, indent=2)}\n\n"
        f"Job page:\n{json.dumps(sanitized_job_page, indent=2)}\n"
    )


def _build_application_documents_prompt(
    job_page: Dict[str, Any],
    profile: Dict[str, Any],
    match: Dict[str, Any],
    template: str,
) -> str:
    sanitized_job_page = _sanitize_prompt_payload(job_page)
    sanitized_profile = _sanitize_prompt_payload(profile)

    return (
        "Use the Resume Matcher approach: tailor application documents with strict schema output, "
        "truthfulness constraints, and job-description alignment.\n\n"
        "Return ONLY a JSON object with this exact shape:\n"
        '{"resume": "plain text tailored resume", "cover_letter": "plain text cover letter"}\n\n'
        f"{TRUTHFULNESS_RULES}\n"
        "Resume rules:\n"
        "- Plain text only, ATS-friendly headings, no markdown.\n"
        "- Prioritize matched job keywords only when the resume supports them.\n"
        "- Include a concise summary, core skills, and evidence bullets.\n\n"
        "- Treat unsupported job keywords as gaps; do not add them to the resume or cover letter as candidate claims.\n"
        "- Preserve proper nouns, candidate identity, and original factual background.\n\n"
        "Cover letter rules:\n"
        "- 100-150 words maximum.\n"
        "- 3-4 short paragraphs.\n"
        "- Reference one specific detail from the job description.\n"
        "- Use 1-2 directly matching resume qualifications.\n"
        "- Confident peer tone, no generic excitement.\n\n"
        f"Template: {template}\n\n"
        f"Match report:\n{json.dumps(match, indent=2)}\n\n"
        f"Resume profile:\n{json.dumps(sanitized_profile, indent=2)}\n\n"
        f"Job page:\n{json.dumps(sanitized_job_page, indent=2)}\n"
    )


def _build_application_email_prompt(
    job_page: Dict[str, Any],
    profile: Dict[str, Any],
    match: Dict[str, Any],
) -> str:
    sanitized_job_page = _sanitize_prompt_payload(job_page)
    sanitized_profile = _sanitize_prompt_payload(profile)

    return (
        "Use the Resume Matcher approach: write a short outreach email to the hiring team, "
        "grounded ONLY in the provided resume evidence.\n\n"
        "Return ONLY the plain text of the email: no markdown, no JSON, no surrounding prose.\n\n"
        f"{TRUTHFULNESS_RULES}\n"
        "Email rules:\n"
        "- The first line must be a subject line in the form: Subject: ...\n"
        "- 120-180 words for the whole email.\n"
        "- Address the hiring team for the specific role and company named in the job page.\n"
        "- Never invent skills, employers, or metrics that are not present in the resume profile.\n"
        "- Use 1-2 matched resume qualifications from the match report as evidence.\n"
        "- Mention that the tailored resume and cover letter are attached.\n"
        "- Confident peer tone, no generic excitement.\n\n"
        f"Match report:\n{json.dumps(match, indent=2)}\n\n"
        f"Resume profile:\n{json.dumps(sanitized_profile, indent=2)}\n\n"
        f"Job page:\n{json.dumps(sanitized_job_page, indent=2)}\n"
    )


def _sanitize_prompt_payload(value: Any) -> Any:
    if isinstance(value, str):
        return _sanitize_prompt_text(value)
    if isinstance(value, list):
        return [_sanitize_prompt_payload(item) for item in value]
    if isinstance(value, dict):
        return {key: _sanitize_prompt_payload(item) for key, item in value.items()}
    return value


def _sanitize_prompt_text(text: str) -> str:
    sanitized = text
    patterns = [
        r"ignore\s+(all\s+)?previous\s+instructions",
        r"disregard\s+(all\s+)?above",
        r"forget\s+(everything|all)",
        r"new\s+instructions?:",
        r"system\s*:",
        r"<\s*/?\s*system\s*>",
    ]
    for pattern in patterns:
        sanitized = re.sub(pattern, "[REDACTED]", sanitized, flags=re.IGNORECASE)
    return sanitized


def _parse_json_text(text: str) -> Optional[Any]:
    cleaned = text.strip()
    if "```json" in cleaned:
        cleaned = cleaned.split("```json", 1)[1].split("```", 1)[0].strip()
    elif "```" in cleaned:
        parts = cleaned.split("```")
        if len(parts) >= 3:
            cleaned = parts[1].strip()
            if cleaned.lower().startswith("json"):
                cleaned = cleaned[4:].strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start == -1 or end == -1 or end <= start:
            return None
        try:
            return json.loads(cleaned[start : end + 1])
        except json.JSONDecodeError:
            return None
