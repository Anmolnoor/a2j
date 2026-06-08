# Phase 4 - Job Details States

## Purpose

Build Job Details as the record editor and action hub for a single application. This phase covers the new wishlist record state and the selected ready-to-apply Twine job.

## Pages Covered

- Job Details page - new wishlist record.
- Job Details page - selected ready-to-apply job.

## What We Will Build

1. New wishlist record state:
   - Empty company and role fields.
   - Wishlist status selected.
   - Application URL filled.
   - Pasted job description in notes.
   - Resume and cover-letter path fields empty or disabled until generation completes.
   - Current work side panel explaining that saving can prepare documents.
   - Workflow steps: Wishlist, Prepare, Apply, Track.
2. Ready-to-apply Twine state:
   - Company: Twine.
   - Title: URGENT: REACT DEVELOPER NEEDED TO FIX PRODUCTION DASHBOARD.
   - Status: Ready to Apply.
   - Application URL filled.
   - Resume path filled.
   - Cover-letter path filled.
   - Notes/job description filled.
   - Document actions for Open Application, Open Resume, Open Cover Letter, Download Resume, Download Cover Letter, Copy Resume Path, Copy Cover Path.
3. Shared details behavior:
   - Save preserves user-entered details.
   - Prepare Docs only runs when the record is in a valid state.
   - Delete requires confirmation.
   - Copy path and open document actions work from persisted values.

## Backend/API Work

- Clarify the wishlist behavior: either save as wishlist only, or save and immediately prepare. Recommendation: save as wishlist only, then Prepare Wishlist or Prepare Docs starts generation.
- Preserve pasted notes exactly enough for the user to review them.
- Keep generated artifact fields empty until files exist.
- Return clear errors when generation cannot run because no resume exists.

## Frontend Work

- Split detail rendering into `new`, `wishlist`, and `ready_to_apply` variants.
- Add right-side workflow guidance for new wishlist records.
- Add document action grid for ready records.
- Keep labels compact and operational.
- Make long URLs and paths fit without overflowing.

## Acceptance Criteria

- New wishlist record has empty company/role, Wishlist status, URL, and notes.
- Saving does not lose pasted notes.
- Ready Twine job shows the urgent role title and filled document paths.
- Document buttons use the correct field values.
- Long job descriptions and paths do not break layout.

## Verification

1. Open Job Details through the New action.
2. Fill URL and notes while company/role remain empty.
3. Save and reload the page.
4. Select the Twine ready job from Applications.
5. Confirm all document action buttons are enabled only when paths exist.
6. Verify copy path actions write the expected path to clipboard.

## UI Pictures

Place Phase 4 screenshots in `docs/ui-phases/phase-4-job-details-states/images/`.

| Prompt screenshot | File to use |
| --- | --- |
| New wishlist record with empty company/role, URL, pasted notes | `images/job-details-new-wishlist.png` |
| Ready Twine job with generated resume and cover-letter paths | `images/job-details-ready-twine.png` |
