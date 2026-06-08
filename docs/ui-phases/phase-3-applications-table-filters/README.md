# Phase 3 - Applications Table and Filters

## Purpose

Build the Applications page as the dense working table for all tracked jobs. This phase covers both the full six-record state and the filtered Codex state.

## Pages Covered

- Applications page.
- Applications page filtered for "Codex".

## What We Will Build

1. Applications normal page:
   - Page header and local-first status strip.
   - Filter bar with search, company, role, status, from date, to date, and clear.
   - Dense table with company, role, status, applied date, follow-up, documents, application, and updated columns.
   - Rows for Amazon.jobs, EA, LinkedIn, Twine, Codex E2E Smoke, and Epiroc.
   - Status pills for Wishlist, Ready to Apply, and Applied.
   - Document buttons for Resume, Cover, Open Folder or path copy/open actions.
2. Codex filtered state:
   - Search value "Codex".
   - Exactly one row: Codex E2E Smoke / Frontend Verification Engineer.
   - Summary cards or section showing Total 1 and Ready 1.
   - Generated local files section with resume and cover letter paths.
   - Application workflow section showing Resume ready, Cover Letter ready, Applied not started, Follow-up not started.

## Backend/API Work

- Keep filters server-backed or client-backed consistently. Current API supports query, company, role, status, and date filters.
- Ensure filtering for "Codex" returns exactly the Codex E2E Smoke row in fixture mode.
- Include document path fields in every ready record.
- Add updated timestamps if the table needs them.

## Frontend Work

- Upgrade the existing table to the denser target layout.
- Add stable button/icon treatment for document actions.
- Keep row click navigation to Job Details.
- Add filtered summary panel below the table.
- Keep table usable on narrow screens through horizontal scrolling without layout breakage.

## Acceptance Criteria

- Full table shows the six requested companies.
- Status pills and document buttons are visible on each row.
- Searching "Codex" shows exactly one row.
- Filtered state shows Total 1 / Ready 1.
- Clearing filters restores all six rows.
- Document actions do not trigger row selection accidentally.

## Verification

1. Load fixture application list.
2. Confirm the six company rows render.
3. Apply "Codex" search and confirm one row.
4. Click Resume and Cover buttons and verify they use the saved paths.
5. Click the row and confirm it opens Job Details.
6. Check table density and wrapping at desktop and mobile widths.

## UI Pictures

Place Phase 3 screenshots in `docs/ui-phases/phase-3-applications-table-filters/images/`.

| Prompt screenshot | File to use |
| --- | --- |
| Applications normal table with six rows | `images/applications-normal-six-rows.png` |
| Applications filtered to Codex E2E Smoke | `images/applications-filtered-codex.png` |
| Dense dashboard reference for table/workspace density | `images/applications-dashboard-density-reference.png` |
