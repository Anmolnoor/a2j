# Local Job Assistant UI Phase Plan

## Context & Problem

The app already has a FastAPI backend and a static dashboard with three panels: Overview, Applications, and Job Details. The target UI expands this into a local-first workspace with twelve requested UI surfaces: four Overview states, two Applications states, two Job Details states, Generated Package Review, Resumes, Match Reports, and Settings.

Current risk: the product state is not yet strict enough. A record can be `wishlist`, `ready_to_apply`, or part of a running background workflow, and the UI must show one consistent truth across the sidebar, topbar, current-work panel, tables, and review pages.

## Goals

- Build the twelve requested UI surfaces in six controlled phases.
- Keep all data local and keep offline records usable when AI or Docker checks fail.
- Reuse the current FastAPI/static-dashboard architecture unless a later phase proves it is insufficient.
- Make every phase browser-verifiable with seeded or real local data.
- Preserve the manual-apply boundary: the app prepares documents but never auto-submits jobs.

## Non-Goals

- No SaaS account, sync, or remote database.
- No automated job search or auto-apply.
- No React/Vite migration in this plan unless explicitly approved.
- No broad backend rewrite before the UI state model is clarified.

## Options Considered

**Option A: Expand the existing static FastAPI dashboard.** Keep `app/static/index.html`, `dashboard.css`, and `dashboard.js`, add a small route/state layer, and expose only the API endpoints needed by each screen. This is fastest and fits the current repo.

**Option B: Rebuild the dashboard as a React app.** Move UI state, routes, components, and fixtures into a modern frontend stack. This is cleaner long-term for a larger dashboard, but adds migration work before the product states are fully proven.

## Recommendation

Use Option A for these six phases. The current app is simple, local-first, and already wired to the backend. Build the page/state contract first, then decide later whether React is worth the migration cost.

## Six-Phase Build Plan

Detailed phase files live under [`docs/ui-phases/`](ui-phases/README.md):

- [Phase 1 - UI Shell, State Model, and Verification Fixtures](ui-phases/phase-1-shell-state-fixtures/README.md)
- [Phase 2 - Overview Route States](ui-phases/phase-2-overview-states/README.md)
- [Phase 3 - Applications Table and Filters](ui-phases/phase-3-applications-table-filters/README.md)
- [Phase 4 - Job Details States](ui-phases/phase-4-job-details-states/README.md)
- [Phase 5 - Generated Package Review and Resumes](ui-phases/phase-5-package-review-resumes/README.md)
- [Phase 6 - Match Reports, Settings, and Full Flow QA](ui-phases/phase-6-reports-settings-qa/README.md)

### Phase 1 - UI Shell, State Model, and Verification Fixtures

1. Define the canonical UI routes: Overview, Applications, Job Details, Generated Package Review, Resumes, Match Reports, Settings.
2. Define the canonical states: `first_run`, `normal`, `processing`, `ai_error`, `docker_error`, `offline_usable`.
3. Add fixture data for Amazon.jobs, EA, LinkedIn, Twine, Codex E2E Smoke, and Epiroc so every target surface can be verified without waiting on AI.
4. Update the shared sidebar/topbar/status strip so every page shows AI, Docker, workspace, and current-job state consistently.

Verify: browser can navigate all route placeholders; no console errors; sidebar contains the requested six main items; seeded stats show the expected counts.

### Phase 2 - Overview Route: Four Dashboard States

1. Build Overview normal state: AI ready, six ready applications, stats, current work idle, local workspace panel, recent applications.
2. Build processing state: Current Work hero for Twine / React Dashboard Fix Engineer, loader, resume and cover-letter generation activity log.
3. Build first-run empty state: all stats zero, "No job processing", next steps for import resume, capture job, prepare wishlist, review documents.
4. Build error/offline state: "Start Docker service", "AI check failed", Test AI, Open Settings, Retry, and offline records still usable.

Verify: each Overview state is reproducible from fixture or API state; text does not overlap at desktop and mobile widths; actions are enabled/disabled correctly.

### Phase 3 - Applications Route: Dense Table and Filtered State

1. Build Applications normal page with filter bar, dense table, company/source rows, status pills, and document buttons.
2. Seed or load rows for Amazon.jobs, EA, LinkedIn, Twine, Codex E2E Smoke, and Epiroc.
3. Build "Codex" filtered state with exactly one row: Codex E2E Smoke, Frontend Verification Engineer.
4. Show filtered summary: Total 1 / Ready 1, generated local files, and application workflow status.

Verify: filters are reflected in the table and counts; clearing filters restores six rows; document buttons open/copy/download according to saved paths.

### Phase 4 - Job Details Route: New Wishlist and Ready Job

1. Build new wishlist record state: blank company/role, Wishlist status, URL filled, pasted job description in notes.
2. Keep artifact paths empty until generation is complete unless the record has real paths.
3. Build selected ready-to-apply state for Twine with company, urgent role title, status, URL, resume path, cover-letter path, notes, and document actions.
4. Align Save, Prepare Docs, Open Application, Open Resume, Open Cover Letter, copy path, and delete behavior with the persisted record.

Verify: saving a wishlist record preserves notes and URL; selecting Twine opens the ready state; generated paths remain stable after reload.

### Phase 5 - Generated Package Review and Resumes

1. Add Generated Package Review route for the selected ready job.
2. Render resume preview, cover-letter preview, application answers preview, match summary strip, generated file metadata, and manual-apply callout.
3. Add Resumes route with Master Resume, LayerZero Frontend Resume, Backend Resume, and General Resume.
4. Show keyword chips, focus, imported date, default toggle, readiness score, and last-used context.

Verify: review page opens from Twine ready job; previews load from local generated artifacts; default resume selection persists and affects future package generation.

### Phase 6 - Match Reports, Settings, and Full Flow QA

1. Add Match Reports route with Amazon.jobs Front-End Engineer II selected, 78% match, matched/unsupported keywords, resume evidence, and gaps.
2. Add Settings route with Docker service running, workspace path, Ollama URL/model, hidden API key state, backup/import/export controls.
3. Connect Retry, Test AI, Open Settings, backup/export/import, and workspace path copy/open controls.
4. Run full visual and workflow verification across all twelve surfaces.

Verify: all twelve requested surfaces match their target state; local records remain usable offline; no console errors; automated tests cover API state, route rendering hooks, and core filters.

## Tradeoffs

| Area | Choice | Benefit | Risk | Mitigation |
| --- | --- | --- | --- | --- |
| Frontend stack | Static dashboard first | Fastest path, matches repo | Can get messy as pages grow | Add small route/state helpers before page work |
| Data | Fixtures plus real API | Verifiable screenshots and real flow | Fixture drift | Keep fixtures named as verification data only |
| Workflow | Canonical state model | Avoids contradictory UI | Needs backend/API cleanup | Do Phase 1 before page polish |
| Scope | Six phased surfaces | Clear acceptance gates | Later pages wait | Each phase leaves a usable app |

## Open Questions

- Should the final app include a visible Generated Package Review sidebar item, or should that page appear only after selecting a ready job?
- Should "Open Workspace" reveal in Finder through a local helper, or is browser file/link opening enough for this version?
- Should wishlist records auto-generate immediately on save, or only after clicking Prepare Wishlist?
