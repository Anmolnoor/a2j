# Phase 2 - Overview Route States

## Purpose

Build the Overview page as the main operating dashboard. It must show normal work, processing work, first-run onboarding, and service/AI error states without hiding local records.

## Pages Covered

- Overview page - normal state.
- Overview page - wishlist job processing.
- First-run empty dashboard.
- Error-state dashboard.

## What We Will Build

1. Normal Overview state:
   - AI ready indicator.
   - Six ready applications.
   - Stats for total, wishlist, ready to apply, and applied or follow-ups due.
   - Current Work panel showing no active processing.
   - Local workspace panel with path and mounted status.
   - Recent applications table or summary.
2. Processing Overview state:
   - Current Work hero panel.
   - Twine / React Dashboard Fix Engineer job identity.
   - Loader for resume and cover-letter generation.
   - Activity log with steps such as captured page, selected frontend resume, generating resume, generating cover letter, exporting PDFs.
   - Resume target, cover-letter target, workspace path, and output folder.
3. First-run empty state:
   - All stats zero.
   - "No job processing."
   - Steps: import resume, capture job, prepare wishlist, review documents.
   - Import Resume and Open Resumes actions.
   - Empty applications table and empty document workflow panel.
4. Error/offline state:
   - "Start Docker service" when service is down.
   - "AI check failed" when provider check fails.
   - Test AI, Open Settings, and Retry actions.
   - Explicit message that offline records remain usable.

## Backend/API Work

- Expose current workflow status with enough detail for the activity log.
- Expose AI readiness separately from Docker/service readiness.
- Return local record counts even when AI is unavailable.
- Ensure service errors do not wipe the last known application list in the UI.

## Frontend Work

- Build an Overview state renderer keyed by the Phase 1 state model.
- Add compact stats cards with stable dimensions.
- Add current-work variants for idle, running, and blocked states.
- Add empty-state next steps without turning the page into marketing copy.
- Add warning banner and offline-usable copy for error states.

## Acceptance Criteria

- Normal state shows six ready applications and AI ready.
- Processing state shows Twine / React Dashboard Fix Engineer with a loader and activity log.
- First-run state shows all stats as zero and the four requested next steps.
- Error state shows Start Docker service, AI check failed, Test AI, Open Settings, Retry, and offline records still usable.
- Local records remain visible when only the AI provider fails.

## Verification

1. Load Overview in fixture normal state.
2. Load Overview in fixture processing state.
3. Load Overview with empty workspace fixture.
4. Simulate AI failure and service failure separately.
5. Check desktop and mobile screenshots for text overlap.
6. Confirm Retry and Test AI update only the relevant status, not local records.

## UI Pictures

Place Phase 2 screenshots in `docs/ui-phases/phase-2-overview-states/images/`.

| Prompt screenshot | File to use |
| --- | --- |
| Overview normal: AI ready, six ready applications, local workspace | `images/overview-normal-ai-ready.png` |
| Overview processing: Twine current work, loader, activity log | `images/overview-processing-twine.png` |
| Overview first run: all stats zero, next steps | `images/overview-first-run-empty.png` |
| Overview error/offline: AI check failed, Retry, offline records usable | `images/overview-error-offline.png` |
