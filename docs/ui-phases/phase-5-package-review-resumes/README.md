# Phase 5 - Generated Package Review and Resumes

## Purpose

Build the review workflow after a job is ready and add the resume library needed to make generated packages trustworthy.

## Pages Covered

- Generated Package Review page.
- Resumes page.

## What We Will Build

1. Generated Package Review page:
   - Breadcrumb from Applications to Twine to Generated Package Review.
   - Twine company identity and urgent role title.
   - Ready to Apply status.
   - Summary strip with selected resume, match percent, generated files count, last generated timestamp, and manual-apply-only reminder.
   - Resume Preview panel.
   - Cover Letter Preview panel.
   - Application Answers Preview panel.
   - Actions: Open, Download PDF, Copy Path, Regenerate Package, Approve For Manual Apply, Back.
2. Resumes page:
   - Resume library table with Master Resume, LayerZero Frontend Resume, Backend Resume, and General Resume.
   - Focus column and keyword chips.
   - Imported date.
   - Default toggle.
   - Row actions for preview/edit/more.
   - Detail side panel for selected resume.
   - AI readiness/evidence score and top evidence list.
   - Last-used-for context.

## Backend/API Work

- Add endpoints or helpers to list generated package artifacts for a record.
- Expose resume preview text or safe file links.
- Expose application answers in previewable form.
- Add resume default selection persistence if not already available.
- Include match score and selected resume metadata in the package view model.

## Frontend Work

- Add Generated Package Review route.
- Render local artifact previews in scrollable panels.
- Use compact status pills for Generated, PDF, Local file, and Markdown.
- Add Resumes route with dense table plus right-side inspector.
- Make default resume changes visible immediately.

## Acceptance Criteria

- Twine review page shows resume preview, cover letter preview, and application answers preview.
- Review page shows match summary strip and generated file metadata.
- Approve For Manual Apply does not submit anything automatically.
- Resumes page shows the four requested resumes.
- Master Resume can be shown as the default.
- Keyword chips and readiness/evidence details render without overflow.

## Verification

1. Open Generated Package Review from the ready Twine job.
2. Confirm all three preview panels load.
3. Confirm Open, Download, and Copy Path actions use local generated artifact paths.
4. Open Resumes page.
5. Toggle default resume and reload.
6. Confirm selected default persists and appears in the package-generation context.

## UI Pictures

Place Phase 5 screenshots in `docs/ui-phases/phase-5-package-review-resumes/images/`.

| Prompt screenshot | File to use |
| --- | --- |
| Generated Package Review for Twine | `images/generated-package-review-twine.png` |
| Resumes library with keyword chips and default toggle | `images/resumes-library.png` |
