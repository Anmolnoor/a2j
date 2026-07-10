# Job Application Assistant

Chrome extension plus a Dockerized Python service for creating local, tailored job application artifacts.

## What v1 Does

- Imports one master resume into a local workspace.
- Keeps saved resume variants until you add/change them.
- Auto-selects the best saved resume for each job page, for example frontend vs backend.
- Captures the currently open Chrome job application page.
- Creates a company/job folder under `job-workspace/`.
- Generates ATS-friendly DOCX resume and cover letter files grounded in matched resume evidence.
- Exports generated documents to PDF.
- Drafts answers with Ollama when available, with deterministic local fallback.
- Inserts selected answers into website fields only after a user click.

## What v2 Adds

- **Outreach email draft**: every generated package includes `email.txt`, a short application email grounded in your resume evidence; the dashboard shows it with a "Copy email" button so you can paste it into your own mail client (nothing is ever sent for you).
- **Board view**: the Applications page has a **Table | Board** toggle; the board groups applications into Wishlist, Ready to Apply, Applied, Response, Interviewing, and a combined Closed out column, with a per-card status dropdown and an overdue follow-up badge that can *suggest* marking a job as ghosted (only a click of yours changes the status).
- **Capture wishlist in browser**: a popup button that opens each pending wishlist URL in a background tab, waits for the page to render, captures it with the content script, and updates the existing wishlist record - so JS-heavy job boards (Workday and similar) get real descriptions instead of the empty shell a plain server-side fetch returns.

It does not auto-submit applications and does not perform automated job search.

## Run the Service

The default configuration uses Ollama Cloud:

```bash
OLLAMA_BASE_URL=https://ollama.com/api
OLLAMA_MODEL=glm-5.1:cloud
```

Set `OLLAMA_API_KEY` in a local `.env` file if the cloud model requires your account token.

Start Ollama on the host only if you want local LLM answers instead:

```bash
ollama serve
```

Then start the backend:

```bash
docker compose up --build
```

The API listens on `http://127.0.0.1:8000` and stores files in `./job-workspace`.

Saved resumes live under `job-workspace/master/resumes/`. The popup checks this on startup, so you do not need to upload a resume again unless you want to add or change one.

## Ollama Cloud

For direct Ollama cloud API access, create a local `.env` file from `.env.example` and set:

```bash
OLLAMA_BASE_URL=https://ollama.com/api
OLLAMA_MODEL=glm-5.1:cloud
OLLAMA_API_KEY=your_ollama_api_key
```

Do not commit `.env`. Docker Compose passes these values into the service at runtime.

## Load the Chrome Extension

1. Open `chrome://extensions`.
2. Enable Developer mode.
3. Click **Load unpacked**.
4. Select the `extension/` directory from this repo.
5. Open a job application page and click the extension icon.

### Extension Permissions

- `activeTab`: grants temporary access to the tab you invoked the popup on, so capture and answer insertion work on the page you are looking at.
- `storage`: remembers which application id belongs to which job URL so the popup can reload your generated answers.
- `scripting`: the content script is no longer injected into every page; the popup injects it on demand only when you click a capture or insert action.
- `tabs`: needed by "Capture wishlist in browser" to open each wishlist URL in a background tab, watch for it to finish loading, and close it afterwards.
- `host_permissions` for `http://*/*` and `https://*/*`: used only during a user-initiated "Capture wishlist in browser" run, because Chrome does not allow script injection into background-created tabs under `activeTab` alone; the extension never injects anything unless you click a button.
- `host_permissions` for `127.0.0.1:8000` / `localhost:8000`: lets the popup talk to the local backend API.

## Local Development (no Docker)

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
JOB_WORKSPACE=./job-workspace .venv/bin/uvicorn app.main:app --port 8000
```

Leave `OLLAMA_BASE_URL` unset to use the deterministic local fallback instead of an AI provider.

## Local Test Command

```bash
python3 -m unittest discover -s tests -v
```
