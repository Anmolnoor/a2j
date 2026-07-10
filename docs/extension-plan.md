# Chrome Job Application Assistant Plan

## Summary

Build a Chrome Manifest V3 extension plus a Dockerized Python service. The extension works on the open job application page, captures useful context, shows generated answers, and inserts selected answers directly into fields after a user click. The Python service owns the local workspace, master resume import, document generation, templates, PDF export, and Ollama integration.

The v1 is local-first and approval-driven. Future cloud or home-lab automation is supported by the Dockerized service shape, but automatic job search and auto-apply flows are not part of v1.

## Goals

- Import master resumes once and keep saved variants until the user adds or changes them.
- Auto-select the best saved resume variant per job, for example frontend vs backend.
- Prefer PDF import first, while allowing DOCX, Markdown, and text inputs.
- Store all files under a mounted local workspace.
- Capture company, role, job description, form fields, and questions from the active Chrome tab.
- Generate ATS-friendly DOCX resume and cover-letter artifacts.
- Export generated DOCX files to PDF on demand.
- Let the user switch templates before generation.
- Draft answers with Ollama when available, with a local deterministic fallback.
- Insert selected answers into form fields only after user approval.

## Non-Goals

- Do not auto-submit applications.
- Do not scrape unrelated browsing history.
- Do not automate LinkedIn or other job boards in v1.
- Do not build a SaaS backend in v1.
- Do not invent resume facts that are absent from the master profile.

## Architecture

Use two parts:

1. **Chrome extension**
   - Manifest V3 popup UI.
   - Content script captures page text and form fields.
   - Popup uploads master resume, captures the page, triggers generation, exports PDFs, and inserts answers.
   - Talks to the service at `http://127.0.0.1:8000`.

2. **Dockerized Python service**
   - FastAPI service running in Docker Compose.
   - Mounts the workspace at `/workspace`.
   - Uses `OLLAMA_BASE_URL` and `OLLAMA_MODEL` for local or remote Ollama.
   - Falls back to deterministic answers when Ollama is unavailable.

Suggested workspace layout:

```text
job-workspace/
  master/
    index.json
    resumes/
      frontend-resume/
        resume.original.pdf
        resume.parsed.json
      backend-resume/
        resume.original.pdf
        resume.parsed.json
  companies/
    acme-inc/
      2026-06-04-python-developer/
        job-page.json
        answers.json
        resume.docx
        resume.pdf
        cover-letter.docx
        cover-letter.pdf
```

## V1 Workflow

1. Start Ollama if local LLM drafting is desired.
2. Start the service with Docker Compose.
3. Load the unpacked Chrome extension.
4. Import the master resume from the popup.
5. Add other resume variants if useful, such as frontend and backend.
6. Open a job application page and capture it.
7. The backend selects the best saved resume by keyword/focus match.
8. Select a template.
9. Generate DOCX resume and cover-letter files.
10. Export PDFs when needed.
11. Draft answers for detected fields.
12. Insert selected answers into website fields.

## Public API

- `GET /health`
- `GET /api/templates`
- `GET /api/master-resume/status`
- `POST /api/master-resume/import`
- `POST /api/job-pages/capture`
- `POST /api/applications/generate`
- `POST /api/applications/answers`
- `POST /api/applications/export-pdf`

Application IDs contain slashes, so generation/export endpoints receive `application_id` in the JSON body instead of the URL path.

Generation uses the same core ideas as Resume Matcher: extract job keywords, compare them with the selected master resume, write a match report, emphasize supported keywords, and avoid adding unsupported skills or AI-sounding phrasing.

## Future Automation Direction

The service can later run in a home lab or cloud environment with scheduled jobs. A future version could add search/ranking/queueing workflows for job listings, but that needs separate design for authentication, rate limits, site terms, anti-bot behavior, human approval, and safe failure handling.

## V2+ Candidate Scope

These are explicitly out of scope for the MVP, but can be revisited after the local dashboard flow is useful:

- Login or account support.
- Backend database storage.
- Syncing across devices.
- Browser automation to submit applications.
- AI tailoring or generation workflows.
- File upload and managed document storage.

## Verification

- Unit tests cover workspace creation and artifact generation.
- Static tests verify the Chrome manifest and Docker scaffold.
- JavaScript syntax checks cover extension scripts.
- Docker Compose config validates the service wiring.
