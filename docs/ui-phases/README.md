# UI Phase Directory

This directory breaks the local Job Assistant UI build into six implementation phases. Each phase has one `README.md` with the build plan, acceptance criteria, verification steps, and the UI image filenames that should be used for that phase.

## Phase Index

1. [UI Shell, State Model, and Verification Fixtures](phase-1-shell-state-fixtures/README.md)
2. [Overview Route States](phase-2-overview-states/README.md)
3. [Applications Table and Filters](phase-3-applications-table-filters/README.md)
4. [Job Details States](phase-4-job-details-states/README.md)
5. [Generated Package Review and Resumes](phase-5-package-review-resumes/README.md)
6. [Match Reports, Settings, and Full Flow QA](phase-6-reports-settings-qa/README.md)

## Shared Build Rules

- Keep the app local-first and manual-apply only.
- Reuse the existing FastAPI static dashboard until a React migration is explicitly approved.
- Treat the workflow state model as the source of truth for every page.
- Verify each phase in the browser before moving on.
- Keep fixtures clearly separated from user records.
- Do not let AI or Docker failures block access to local records.
