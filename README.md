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
