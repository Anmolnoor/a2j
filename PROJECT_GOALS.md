# Project Goals

This project is a local-first job application assistant. The core idea is to use a Chrome extension for the browser page and a local Python service for resume storage, matching, document generation, and application tracking.

## Product Goal

Help apply to jobs faster without losing control of the application. The tool should capture the job page, pick the best saved resume, generate useful application artifacts, and help fill form answers, while keeping the final review and submission in the user's hands.

## Main Things We Are Trying To Achieve

- Capture real job application pages from Chrome, including company, role, description, questions, and form fields.
- Keep the user's resume data locally instead of requiring a SaaS account or remote database.
- Import a master resume once and remember it until the user chooses to add, replace, or update resumes.
- Support multiple saved resume variants, such as frontend, backend, and general resumes.
- Automatically select the best saved resume for each job based on the job focus and keyword match.
- Generate ATS-friendly resume and cover-letter artifacts from the selected resume.
- Export generated documents as DOCX and PDF files.
- Generate application-question answers that are grounded in the user's actual resume evidence.
- Avoid inventing skills, experience, or claims that are not present in the saved resume.
- Save match reports so the user can see which job keywords were supported and which were missing.
- Let the user insert generated answers into website fields only after explicit approval.
- Track applications, statuses, notes, document links, and follow-up dates in a local dashboard.
- Keep a wishlist of jobs and process those jobs into ready-to-apply packages.
- Make Ollama work locally or through Ollama Cloud using environment variables.
- Keep secrets, especially API keys, out of committed repo files.

## V1 Boundary

V1 is intentionally local-first and approval-driven.

Included:

- Chrome extension page capture.
- Local FastAPI service.
- Docker Compose runtime.
- Local workspace storage under `job-workspace/`.
- Saved resume variants.
- Resume-to-job matching.
- Application dashboard.
- DOCX, PDF, text, answers, and match-report artifacts.
- Manual answer insertion into job forms.

Not included:

- Auto-submitting applications.
- Automated job search across job boards.
- Scraping unrelated browsing history.
- LinkedIn or job-board automation.
- SaaS accounts, shared cloud database, or multi-device sync.
- Hardcoded API keys or committed secrets.

## Architecture We Are Building Toward

The durable split is:

- `extension/`: Chrome Manifest V3 extension for active-tab context, field detection, popup controls, and approved answer insertion.
- `app/`: FastAPI backend for workspace files, resume parsing, matching, document generation, Ollama calls, and application tracking.
- `app/static/`: Local dashboard for tracking applications, testing AI connectivity, clearing the workspace, opening document links, and managing current work.
- `job-workspace/`: Local generated state, including saved resumes, company/job folders, generated documents, answers, and match reports.

The extension should stay focused on browser and DOM work. The backend should own anything involving files, resume state, AI calls, matching, and generated artifacts.

## Current Workflow

1. Start the backend with Docker Compose.
2. Load the unpacked Chrome extension.
3. Import one or more resumes.
4. Open a job application page.
5. Capture the page from the extension.
6. The backend selects the best saved resume.
7. Generate resume, cover letter, answers, and match report.
8. Export PDFs when needed.
9. Review generated content.
10. Insert selected answers into form fields manually.
11. Track the application and follow-up status in the dashboard.

## Current Implementation Direction

The project has moved beyond a one-page extension into a fuller local application workflow:

- The extension captures pages and talks to `http://127.0.0.1:8000`.
- The backend stores resumes under `job-workspace/master/resumes/`.
- Application files are grouped under company and role folders.
- Generated packages include resume, cover letter, answer, and match-report files.
- The dashboard manages application records, filters, statuses, document links, and current work.
- Wishlist jobs can be converted into ready-to-apply packages.
- Ollama is optional: when available it drafts answers, and when unavailable the backend has deterministic fallback behavior.

## Quality Bar

- Generated resumes and cover letters should be useful, not generic filler.
- Output should be based on resume evidence and job requirements.
- The user should not need to re-upload the same resume every run.
- Frontend/backend resume switching should happen automatically when job focus changes.
- The app should preserve generated artifacts so prior applications remain inspectable.
- The dashboard should make it clear what is ready, what still needs review, and what needs follow-up.
- Local files should be easy to find and open.
- Verification should cover backend behavior, extension syntax, dashboard wiring, Docker config, and Ollama environment handling.

## V2

- Local non-Docker dev setup is documented in the README (venv, dependency install, local run command).
- The URL fetch guard fails closed: DNS hostnames are resolved and blocked when any resolved address is loopback, private, link-local, reserved, or multicast.
- The extension content script is injected on demand from the popup instead of running on every page.
- Every generated package includes an outreach email draft (`email.txt`) with an AI path and a deterministic fallback, surfaced in the dashboard with a copy button.
- The dashboard has a Kanban board view with `response_received` and `ghosted` statuses alongside the existing table.
- Wishlist records with URLs can be captured from the browser via the extension, so JS-heavy job boards produce enriched job pages instead of empty shells.

## Board Automation Boundary

Status transitions on the board follow one rule: the system only moves a record automatically when it can verify the transition itself. Today that is exactly one transition - `wishlist -> ready_to_apply` when a package is generated. Every outcome state (`applied`, `response_received`, `interviewing`, `offer`, `rejected`, `ghosted`, `closed`) is set manually through the UI. The board may *suggest* an action (an overdue follow-up shows a "Suggest: Ghosted?" button), but it never applies one on its own.

## Next Priorities

- Improve the quality of generated resume and cover-letter content from real job pages.
- Tighten the current-work flow so the next application step is obvious.
- Add better user-facing errors when Ollama, Docker, or workspace setup is missing.
- Keep the v1 workflow manual and approval-based until the local assistant is reliably useful.
