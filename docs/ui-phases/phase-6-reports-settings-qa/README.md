# Phase 6 - Match Reports, Settings, and Full Flow QA

## Purpose

Finish the dashboard with the analysis and configuration pages, then verify the full product flow across all twelve requested UI surfaces.

## Pages Covered

- Match Reports page.
- Settings page.
- Full end-to-end UI verification across all pages and states.

## What We Will Build

1. Match Reports page:
   - Saved reports list.
   - Amazon.jobs / Front-End Engineer II selected.
   - 78% estimated match.
   - Selected resume: Frontend Resume.
   - Matched keyword chips.
   - Unsupported/missing keyword chips.
   - Resume evidence section.
   - Extracted evidence panel.
   - Gaps To Avoid Claiming warning box.
   - Document outputs table with Resume PDF, Cover Letter PDF, Match Report JSON, Notes MD, Keyword Diff CSV.
   - Footer metadata: last synced, source job URL, report confidence.
2. Settings page:
   - Docker service running.
   - Workspace path.
   - Ollama URL and model.
   - API key configured but hidden.
   - Test AI action.
   - Open Workspace action.
   - Export Backup and Import Backup controls.
   - Data safety panel explaining local-first behavior and manual apply.
3. Full-flow QA:
   - Verify every requested page/state from the original list.
   - Verify offline local records remain usable.
   - Verify AI check failures do not block table/detail navigation.
   - Verify no page has broken layout at desktop or mobile widths.

## Backend/API Work

- Add report listing and detail shape if the current match report data is not exposed.
- Add settings/status endpoint for Docker/service, workspace path, Ollama base URL, model, and hidden API key state.
- Add backup export/import endpoints or connect existing import/export to Settings.
- Keep API key value hidden in every response.

## Frontend Work

- Build two-pane Match Reports layout.
- Render keyword chips as supported and unsupported groups.
- Add document output action buttons.
- Build Settings cards for Service, Workspace, AI Provider, and Data Safety.
- Wire Test AI, Retry, Open Settings, Export Backup, Import Backup, and workspace copy/open behavior.

## Acceptance Criteria

- Match Reports page shows Amazon.jobs Front-End Engineer II with 78% match.
- Matched and unsupported keywords are visibly separated.
- Resume evidence and gaps are visible and readable.
- Settings shows Docker running, workspace path, Ollama URL/model, hidden API key, and backup controls.
- API key is never rendered as plaintext.
- All twelve requested surfaces are browser-verified.

## Verification

1. Open Match Reports with fixture data.
2. Select Amazon.jobs and confirm report details.
3. Test document output actions.
4. Open Settings and confirm service, workspace, and AI provider state.
5. Run backup export/import checks.
6. Run final browser sweep across all pages and states.
7. Run automated tests for API state, route hooks, filtering, and document path behavior.

## UI Pictures

Place Phase 6 screenshots in `docs/ui-phases/phase-6-reports-settings-qa/images/`.

| Prompt screenshot | File to use |
| --- | --- |
| Match Reports with Amazon.jobs selected and 78% match | `images/match-reports-amazon.png` |
| Settings with Docker running, Ollama config, hidden API key, backups | `images/settings-local-runtime.png` |
