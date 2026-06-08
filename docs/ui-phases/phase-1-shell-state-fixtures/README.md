# Phase 1 - UI Shell, State Model, and Verification Fixtures

## Purpose

Set the foundation for all twelve target UI surfaces before polishing individual pages. This phase makes the app navigable, gives every page a common shell, and defines the state contract that later pages use.

## UI Pictures

Place the Phase 1 screenshots in `docs/ui-phases/phase-1-shell-state-fixtures/images/`.

| Prompt screenshot | File to use | Markdown call |
| --- | --- | --- |
| Shared overview shell with dark sidebar and top action bar | `images/shared-shell-overview.png` | `![Shared overview shell](images/shared-shell-overview.png)` |
| Settings shell with service/workspace cards and sidebar state | `images/shared-shell-settings.png` | `![Settings shell](images/shared-shell-settings.png)` |
| Generated Package Review shell on a deeper route | `images/shared-shell-package-review.png` | `![Package review shell](images/shared-shell-package-review.png)` |

## Pages Covered

- Shared sidebar and topbar used by all pages.
- Route placeholders for Overview, Applications, Job Details, Generated Package Review, Resumes, Match Reports, and Settings.
- Shared status surfaces for AI readiness, Docker readiness, workspace health, and current job.

## What We Will Build

1. Replace the current three-page sidebar with the target navigation: Overview, Applications, Job Details, Resumes, Match Reports, Settings.
2. Decide how Generated Package Review is reached. Default recommendation: hidden route opened from a ready-to-apply job, not a permanent sidebar item.
3. Add a small client-side route registry so each page can render from one `currentPage` value instead of ad hoc button toggles.
4. Define the canonical UI state names:
   - `first_run`
   - `normal`
   - `processing`
   - `ai_error`
   - `docker_error`
   - `offline_usable`
5. Define one dashboard view model that includes:
   - AI status and provider metadata.
   - Docker/service status.
   - Workspace path and local availability.
   - Current workflow job, step, and activity log.
   - Application, resume, report, and document counts.
6. Add verification fixture data for:
   - Amazon.jobs / Front-End Engineer II
   - Electronic Arts / Software Engineer, Frontend
   - LinkedIn / Frontend Engineer
   - Twine / React Dashboard Fix Engineer
   - Codex E2E Smoke / Frontend Verification Engineer
   - Epiroc / Web Developer
7. Add fixture resume records:
   - Master Resume
   - LayerZero Frontend Resume
   - Backend Resume
   - General Resume
8. Add fixture match report records, generated documents, and local paths that later pages can render.

## Backend/API Work

- Add or adapt a lightweight dashboard summary endpoint if the current API cannot provide shell-level state cleanly.
- Keep tracker CRUD endpoints intact.
- Add fixture seeding only for development/verification, not as automatic production data.
- Decide whether wishlist generation starts on save or only from Prepare Wishlist.

## Frontend Work

- Extract shared shell rendering from page-specific rendering.
- Add stable CSS layout primitives for dense tables, panels, status pills, document action buttons, and two-column detail forms.
- Normalize topbar action placement across pages: Test AI, New, Prepare Wishlist, Export JSON, Import JSON.
- Ensure page titles and sidebar active states cannot drift apart.

## Acceptance Criteria

- All target routes can be opened without console errors.
- Sidebar shows the six requested main items.
- Topbar shows AI, Docker/service, current job, and workspace state consistently.
- Fixture data can produce the expected counts and named records.
- Empty, normal, processing, and error state names are visible in the code as explicit states.

## Verification

1. Start the local service.
2. Open the dashboard in a browser.
3. Navigate through every route placeholder.
4. Confirm no page has horizontal overflow at desktop width.
5. Confirm mobile layout collapses the sidebar without covering content.
6. Confirm fixture mode can show six application records and four resume records.

## Image Checklist

- Add `images/shared-shell-overview.png`.
- Add `images/shared-shell-settings.png`.
- Add `images/shared-shell-package-review.png`.
- Confirm the three Markdown calls above render in this README.
