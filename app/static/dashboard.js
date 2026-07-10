const API_BASE = "";
const statuses = [
  "wishlist",
  "ready_to_apply",
  "applied",
  "response_received",
  "interviewing",
  "offer",
  "rejected",
  "ghosted",
  "closed",
];
const BOARD_COLUMNS = [
  { title: "Wishlist", statuses: ["wishlist"] },
  { title: "Ready to Apply", statuses: ["ready_to_apply"] },
  { title: "Applied", statuses: ["applied"] },
  { title: "Response", statuses: ["response_received"] },
  { title: "Interviewing", statuses: ["interviewing"] },
  { title: "Closed out", statuses: ["offer", "rejected", "ghosted", "closed"] },
];

let applications = [];
let selectedId = "";
let workingApplication = null;
let toastTimer = null;
let activityLog = [];
let processingWishlist = false;
let applicationsView = "table";

const els = {
  serviceStatus: document.getElementById("serviceStatus"),
  totalStat: document.getElementById("totalStat"),
  wishlistStat: document.getElementById("wishlistStat"),
  readyStat: document.getElementById("readyStat"),
  followUpStat: document.getElementById("followUpStat"),
  currentWorkPanel: document.getElementById("currentWorkPanel"),
  currentWorkTitle: document.getElementById("currentWorkTitle"),
  currentWorkMeta: document.getElementById("currentWorkMeta"),
  currentWorkStatus: document.getElementById("currentWorkStatus"),
  currentWorkDocs: document.getElementById("currentWorkDocs"),
  currentWorkLoader: document.getElementById("currentWorkLoader"),
  currentWorkLoadingText: document.getElementById("currentWorkLoadingText"),
  currentWorkNext: document.getElementById("currentWorkNext"),
  currentWorkActions: document.getElementById("currentWorkActions"),
  navCurrentJobName: document.getElementById("navCurrentJobName"),
  pageButtons: document.querySelectorAll("[data-page-target]"),
  pagePanels: document.querySelectorAll("[data-page-panel]"),
  activityLog: document.getElementById("activityLog"),
  applicationRows: document.getElementById("applicationRows"),
  tableView: document.getElementById("tableView"),
  boardView: document.getElementById("boardView"),
  tableViewButton: document.getElementById("tableViewButton"),
  boardViewButton: document.getElementById("boardViewButton"),
  filterForm: document.getElementById("filterForm"),
  applicationForm: document.getElementById("applicationForm"),
  detailTitle: document.getElementById("detailTitle"),
  detailSubtitle: document.getElementById("detailSubtitle"),
  deleteButton: document.getElementById("deleteButton"),
  testAiButton: document.getElementById("testAiButton"),
  newApplicationButton: document.getElementById("newApplicationButton"),
  processWishlistButton: document.getElementById("processWishlistButton"),
  clearFiltersButton: document.getElementById("clearFiltersButton"),
  clearWorkspaceButton: document.getElementById("clearWorkspaceButton"),
  exportButton: document.getElementById("exportButton"),
  importInput: document.getElementById("importInput"),
  resumeRows: document.getElementById("resumeRows"),
  resumeImportInput: document.getElementById("resumeImportInput"),
  packagePanel: document.getElementById("packagePanel"),
  matchSummary: document.getElementById("matchSummary"),
  matchKeywords: document.getElementById("matchKeywords"),
  resumePreview: document.getElementById("resumePreview"),
  coverLetterPreview: document.getElementById("coverLetterPreview"),
  emailPreview: document.getElementById("emailPreview"),
  copyEmailButton: document.getElementById("copyEmailButton"),
  answersPreview: document.getElementById("answersPreview"),
  toast: document.getElementById("toast"),
};

async function api(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, options);
  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `Request failed: ${response.status}`);
  }
  return response.json();
}

function formValues(form) {
  return Object.fromEntries(new FormData(form).entries());
}

function trackerQuery() {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(formValues(els.filterForm))) {
    if (value) {
      params.set(key, value);
    }
  }
  return params.toString() ? `?${params}` : "";
}

async function loadApplications(options = {}) {
  const data = await api(`/api/tracker/applications${trackerQuery()}`);
  applications = data.applications || [];
  renderStats();
  renderTable();
  renderBoard();
  if (selectedId) {
    const selected = applications.find((item) => item.id === selectedId);
    if (selected) {
      fillForm(selected);
    }
  }
  els.serviceStatus.textContent = "Service ready";
  if (workingApplication && workingApplication.id) {
    workingApplication = applications.find((item) => item.id === workingApplication.id) || workingApplication;
  }
  renderCurrentWork(workingApplication);
  if (options.processWishlist === true) {
    processWishlistRecords().catch((error) => {
      recordActivity(`Wishlist processing failed: ${error.message}`);
      toast(error.message);
    });
  }
}

function renderStats() {
  const today = new Date().toISOString().slice(0, 10);
  const hasWishlist = applications.some((item) => item.status === "wishlist");
  els.totalStat.textContent = applications.length;
  els.wishlistStat.textContent = applications.filter((item) => item.status === "wishlist").length;
  els.readyStat.textContent = applications.filter((item) => item.status === "ready_to_apply").length;
  els.followUpStat.textContent = applications.filter((item) => item.nextFollowUpDate && item.nextFollowUpDate <= today).length;
  els.processWishlistButton.disabled = processingWishlist || !hasWishlist;
}

function renderTable() {
  els.applicationRows.innerHTML = "";
  if (!applications.length) {
    const row = document.createElement("tr");
    row.innerHTML = '<td colspan="7" class="muted">No applications match the current filters.</td>';
    els.applicationRows.append(row);
    return;
  }

  for (const application of applications) {
    const row = document.createElement("tr");
    if (application.id === selectedId) {
      row.className = "selected";
    }
    row.innerHTML = `
      <td><strong>${escapeHtml(application.company || "Unknown company")}</strong><div class="muted">${escapeHtml(application.location || "")}</div></td>
      <td>${escapeHtml(application.role || "Unknown role")}<div class="muted">${escapeHtml(application.salaryRange || "")}</div></td>
      <td><span class="status-pill status-${escapeHtml(application.status)}">${escapeHtml(formatStatus(application.status))}</span></td>
      <td>${escapeHtml(application.appliedDate || "")}</td>
      <td>${escapeHtml(application.nextFollowUpDate || "")}</td>
      <td><div class="link-row">${documentButton("Resume", application.resumeUrl)}${documentButton("Cover", application.coverLetterUrl)}</div></td>
      <td><div class="link-row">${documentButton("Open", application.applicationUrl)}</div></td>
    `;
    row.addEventListener("click", () => selectApplication(application.id));
    els.applicationRows.append(row);
  }
}

function setApplicationsView(view) {
  applicationsView = view;
  els.tableView.hidden = view !== "table";
  els.boardView.hidden = view !== "board";
  els.tableViewButton.classList.toggle("active", view === "table");
  els.boardViewButton.classList.toggle("active", view === "board");
}

function isOverdueFollowUp(application) {
  const today = new Date().toISOString().slice(0, 10);
  return Boolean(
    application.nextFollowUpDate &&
      application.nextFollowUpDate < today &&
      ["applied", "response_received"].includes(application.status)
  );
}

function renderBoard() {
  els.boardView.innerHTML = "";
  const board = document.createElement("div");
  board.className = "board";
  for (const column of BOARD_COLUMNS) {
    const cards = applications.filter((item) => column.statuses.includes(item.status));
    const columnEl = document.createElement("section");
    columnEl.className = "board-column";
    const heading = document.createElement("h3");
    heading.textContent = `${column.title} (${cards.length})`;
    columnEl.append(heading);
    if (!cards.length) {
      const empty = document.createElement("p");
      empty.className = "muted";
      empty.textContent = "No jobs here.";
      columnEl.append(empty);
    }
    for (const application of cards) {
      columnEl.append(boardCard(application, column));
    }
    board.append(columnEl);
  }
  els.boardView.append(board);
}

function boardCard(application, column) {
  const card = document.createElement("article");
  card.className = "board-card";

  if (column.statuses.length > 1) {
    const badge = document.createElement("span");
    badge.className = `status-pill status-${application.status}`;
    badge.textContent = formatStatus(application.status);
    card.append(badge);
  }

  const title = document.createElement("strong");
  title.textContent = application.company || "Unknown company";
  card.append(title);

  const role = document.createElement("div");
  role.textContent = application.role || "Unknown role";
  card.append(role);

  if (application.source) {
    const source = document.createElement("div");
    source.className = "muted";
    source.textContent = application.source;
    card.append(source);
  }

  if (application.nextFollowUpDate) {
    const today = new Date().toISOString().slice(0, 10);
    const followUp = document.createElement("div");
    followUp.className = application.nextFollowUpDate < today ? "board-followup overdue" : "board-followup muted";
    followUp.textContent = `Follow-up ${application.nextFollowUpDate}`;
    card.append(followUp);
  }

  if (isOverdueFollowUp(application)) {
    const overdueRow = document.createElement("div");
    overdueRow.className = "link-row";
    const overdueBadge = document.createElement("span");
    overdueBadge.className = "overdue-badge";
    overdueBadge.textContent = "Overdue";
    const suggestButton = document.createElement("button");
    suggestButton.type = "button";
    suggestButton.textContent = "Suggest: Ghosted?";
    suggestButton.addEventListener("click", (event) => {
      event.stopPropagation();
      updateApplicationStatus(application.id, "ghosted").catch((error) => toast(error.message));
    });
    overdueRow.append(overdueBadge, suggestButton);
    card.append(overdueRow);
  }

  const docs = document.createElement("div");
  docs.className = "link-row";
  docs.innerHTML = `${documentButton("Resume", application.resumeUrl)}${documentButton("Cover", application.coverLetterUrl)}`;
  card.append(docs);

  const hint = document.createElement("p");
  hint.className = "board-hint muted";
  hint.textContent = nextStepFor(application).text;
  card.append(hint);

  const statusLabel = document.createElement("label");
  statusLabel.className = "board-status";
  statusLabel.textContent = "Status";
  const select = document.createElement("select");
  for (const status of statuses) {
    const option = document.createElement("option");
    option.value = status;
    option.textContent = formatStatus(status);
    option.selected = status === application.status;
    select.append(option);
  }
  select.addEventListener("click", (event) => event.stopPropagation());
  select.addEventListener("change", (event) => {
    event.stopPropagation();
    updateApplicationStatus(application.id, select.value).catch((error) => toast(error.message));
  });
  statusLabel.append(select);
  card.append(statusLabel);

  card.addEventListener("click", () => selectApplication(application.id));
  return card;
}

async function updateApplicationStatus(id, status) {
  const updated = await api(`/api/tracker/applications/${encodeURIComponent(id)}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ status }),
  });
  setWorkingApplication(updated);
  recordActivity(`Moved ${updated.company || "job"} to ${formatStatus(status)}`);
  toast(`Status: ${formatStatus(status)}`);
  await loadApplications();
}

function documentButton(label, value) {
  if (!value) {
    return '<span class="muted">-</span>';
  }
  return `<button type="button" data-open-value="${escapeHtml(value)}">${label}</button>`;
}

function selectApplication(id) {
  const application = applications.find((item) => item.id === id);
  if (!application) {
    return;
  }
  selectedId = id;
  fillForm(application);
  renderTable();
  showPage("details");
  recordActivity(`Selected ${application.company || "job"}${application.role ? ` - ${application.role}` : ""}`);
}

function fillForm(application) {
  for (const [key, value] of Object.entries(application)) {
    const input = els.applicationForm.elements[key];
    if (input) {
      input.value = value || "";
    }
  }
  els.detailTitle.textContent = application.company || "Application detail";
  els.detailSubtitle.textContent = application.role || "No role set";
  els.deleteButton.disabled = !application.id;
  if (application.id) {
    loadArtifacts(application.id).catch(() => {
      els.packagePanel.hidden = true;
    });
  } else {
    els.packagePanel.hidden = true;
  }
}

async function loadArtifacts(id) {
  const artifacts = await api(`/api/tracker/applications/${encodeURIComponent(id)}/artifacts`);
  const report = artifacts.match_report;
  const previews = artifacts.previews || {};
  const answers = artifacts.answers || [];
  const hasContent = Boolean(report || previews.resume || previews.cover_letter || previews.email || answers.length);
  els.packagePanel.hidden = !hasContent;
  if (!hasContent) {
    return;
  }
  els.matchSummary.textContent = report
    ? `${report.match_percentage}% keyword match using ${report.selected_resume_label || report.selected_resume_id || "saved resume"}`
    : "No match report yet. Prepare this job from the wishlist to generate one.";
  els.matchKeywords.innerHTML = report
    ? [
        ...(report.matched_keywords || []).map(
          (keyword) => `<span class="status-pill status-ready_to_apply">${escapeHtml(keyword)}</span>`
        ),
        ...(report.unsupported_keywords || []).map(
          (keyword) => `<span class="status-pill status-rejected">${escapeHtml(keyword)}</span>`
        ),
      ].join("")
    : "";
  els.resumePreview.textContent = previews.resume || "Not generated yet.";
  els.coverLetterPreview.textContent = previews.cover_letter || "Not generated yet.";
  els.emailPreview.value = previews.email || "Not generated yet.";
  els.copyEmailButton.disabled = !previews.email;
  els.answersPreview.innerHTML = answers.length
    ? answers
        .map(
          (item) =>
            `<li><strong>${escapeHtml(item.label || item.field_id || "Question")}</strong><br />${escapeHtml(item.answer || "")}</li>`
        )
        .join("")
    : '<li class="muted">No answers generated. Answers come from captured form fields.</li>';
}

function resetForm() {
  selectedId = "";
  els.applicationForm.reset();
  els.applicationForm.elements.status.value = "wishlist";
  els.applicationForm.elements.id.value = "";
  els.detailTitle.textContent = "New application";
  els.detailSubtitle.textContent = "Create a record or select an existing row.";
  els.deleteButton.disabled = true;
  els.packagePanel.hidden = true;
  renderTable();
  showPage("details");
  recordActivity("Started a new application record");
}

async function saveApplication(event) {
  event.preventDefault();
  const payload = formValues(els.applicationForm);
  const id = payload.id;
  const path = id ? `/api/tracker/applications/${encodeURIComponent(id)}` : "/api/tracker/applications";
  const method = id ? "PUT" : "POST";
  setWorkingApplication({
    ...payload,
    status: payload.status || "wishlist",
  });
  recordActivity(id ? "Updating application record" : "Saving wishlist job");
  setCurrentWorkLoading(true, id ? "Updating application..." : "Saving job...");
  try {
    const saved = await api(path, {
      method,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    selectedId = saved.id;
    setWorkingApplication(saved);
    recordActivity(saved.status === "ready_to_apply" ? "Resume and cover letter are ready" : "Application saved to wishlist");
    toast(saved.status === "ready_to_apply" ? "Application package ready" : "Application saved to wishlist");
    await loadApplications();
  } finally {
    setCurrentWorkLoading(false);
  }
}

async function processWishlistRecords() {
  const pendingWishlist = applications.find((item) => item.status === "wishlist");
  if (processingWishlist || !pendingWishlist) {
    return;
  }
  processingWishlist = true;
  setWorkingApplication(pendingWishlist);
  setCurrentWorkLoading(true, "Preparing wishlist jobs...");
  recordActivity("Processing wishlist jobs");
  try {
    const result = await api("/api/application-workflows/process-wishlist", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ template: "ats-basic" }),
    });
    if (result.status === "running") {
      recordActivity("Wishlist processor is already running");
    }
    await pollWishlistProcessing();
  } finally {
    processingWishlist = false;
    setCurrentWorkLoading(false);
  }
}

async function pollWishlistProcessing() {
  for (let attempt = 0; attempt < 80; attempt += 1) {
    await delay(2500);
    await loadApplications({ processWishlist: false });
    const status = await api("/api/application-workflows/process-wishlist");
    if (status.last_error) {
      throw new Error(status.last_error);
    }
    const pendingWishlist = applications.find((item) => item.status === "wishlist");
    if (!pendingWishlist) {
      const processed = status.last_result && Number(status.last_result.processed_count || 0);
      const preparedRecord = status.last_result && status.last_result.records && status.last_result.records[0];
      if (preparedRecord) {
        setWorkingApplication(preparedRecord);
      }
      recordActivity(processed ? `Prepared ${processed} wishlist job${processed === 1 ? "" : "s"}` : "Wishlist jobs are ready");
      toast("Wishlist package ready");
      return;
    }
    setWorkingApplication(pendingWishlist);
    setCurrentWorkLoading(true, "Preparing wishlist jobs...");
    if (status.status === "idle") {
      recordActivity("Wishlist processor stopped with pending jobs");
      return;
    }
  }
  recordActivity("Wishlist processor is still running");
}

function delay(ms) {
  return new Promise((resolve) => window.setTimeout(resolve, ms));
}

async function deleteApplication() {
  const id = els.applicationForm.elements.id.value;
  if (!id) {
    return;
  }
  const confirmed = window.confirm("Delete this application record?");
  if (!confirmed) {
    return;
  }
  await api(`/api/tracker/applications/${encodeURIComponent(id)}`, { method: "DELETE" });
  if (workingApplication && workingApplication.id === id) {
    setWorkingApplication(null);
  }
  resetForm();
  recordActivity("Deleted application record");
  toast("Application deleted");
  await loadApplications();
}

function currentApplication() {
  return workingApplication;
}

function nextStepFor(application) {
  if (!application) {
    if (!applications.length) {
      return {
        text: "First step: import a resume on the Resumes page, then capture a job with the extension.",
        actions: [],
      };
    }
    const wishlistCount = applications.filter((item) => item.status === "wishlist").length;
    if (wishlistCount) {
      return {
        text: `${wishlistCount} wishlist job${wishlistCount === 1 ? "" : "s"} waiting. Prepare packages next.`,
        actions: [{ label: "Prepare Wishlist", run: () => processWishlistRecords() }],
      };
    }
    return { text: "Pick a job from Applications to continue.", actions: [] };
  }

  const openDetails = { label: "Open Details", run: () => selectApplication(application.id) };
  switch (application.status) {
    case "wishlist":
      return {
        text: "Next: prepare the resume and cover letter package.",
        actions: [{ label: "Prepare Now", run: () => processWishlistRecords() }],
      };
    case "ready_to_apply":
      return {
        text: "Next: review the package, submit on the company site, then mark as applied.",
        actions: [
          { label: "Review Package", run: () => selectApplication(application.id) },
          { label: "Mark Applied", run: () => markApplied(application.id) },
        ],
      };
    case "applied":
      if (application.nextFollowUpDate) {
        return { text: `Applied. Follow up on ${application.nextFollowUpDate}.`, actions: [openDetails] };
      }
      return {
        text: "Next: set a follow-up date so this application does not go stale.",
        actions: [{ label: "Follow up in 7 days", run: () => scheduleFollowUp(application.id) }, openDetails],
      };
    case "response_received":
      return { text: "Response received. Next: reply and schedule the next step.", actions: [openDetails] };
    case "interviewing":
      return { text: "Next: prep for the interview and log notes in Job Details after.", actions: [openDetails] };
    case "ghosted":
      return { text: "No response after follow-up. Close it out or send one last nudge.", actions: [openDetails] };
    case "offer":
      return { text: "Offer stage. Update the status once you decide.", actions: [openDetails] };
    default:
      return { text: "Closed. Pick the next wishlist job.", actions: [] };
  }
}

function renderNextStep(application) {
  const step = nextStepFor(application);
  els.currentWorkNext.textContent = step.text;
  els.currentWorkActions.innerHTML = "";
  for (const action of step.actions) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = action.label;
    button.addEventListener("click", () => Promise.resolve(action.run()).catch((error) => toast(error.message)));
    els.currentWorkActions.append(button);
  }
}

async function markApplied(id) {
  const updated = await api(`/api/tracker/applications/${encodeURIComponent(id)}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ status: "applied", appliedDate: new Date().toISOString().slice(0, 10) }),
  });
  setWorkingApplication(updated);
  recordActivity(`Marked ${updated.company || "job"} as applied`);
  toast("Marked as applied");
  await loadApplications();
}

async function scheduleFollowUp(id) {
  const followUp = new Date(Date.now() + 7 * 86400000).toISOString().slice(0, 10);
  const updated = await api(`/api/tracker/applications/${encodeURIComponent(id)}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ nextFollowUpDate: followUp }),
  });
  setWorkingApplication(updated);
  recordActivity(`Follow-up scheduled for ${followUp}`);
  toast(`Follow-up on ${followUp}`);
  await loadApplications();
}

function renderCurrentWork(application = currentApplication()) {
  renderNextStep(application);
  if (!application) {
    els.currentWorkTitle.textContent = "No job processing";
    els.navCurrentJobName.textContent = "No job processing";
    els.currentWorkMeta.textContent = "Save a wishlist job to start resume and cover letter generation.";
    els.currentWorkStatus.textContent = "Idle";
    els.currentWorkStatus.className = "status-pill";
    els.currentWorkDocs.innerHTML = '<span class="muted">No documents yet.</span>';
    renderActivityLog();
    return;
  }

  const company = application.company || "Unknown company";
  const role = application.role || "Unknown role";
  const meta = [application.location, application.salaryRange, application.source].filter(Boolean).join(" · ");
  els.currentWorkTitle.textContent = `${company} - ${role}`;
  els.navCurrentJobName.textContent = `${company} - ${role}`;
  els.currentWorkMeta.textContent = meta || application.applicationUrl || "Working from saved job details.";
  els.currentWorkStatus.textContent = formatStatus(application.status);
  els.currentWorkStatus.className = `status-pill status-${escapeHtml(application.status)}`;
  els.currentWorkDocs.innerHTML = `${documentButton("Resume", application.resumeUrl)}${documentButton("Cover", application.coverLetterUrl)}${documentButton("Application", application.applicationUrl)}`;
  renderActivityLog();
}

function setWorkingApplication(application) {
  workingApplication = application || null;
  renderCurrentWork(workingApplication);
}

function showPage(target) {
  for (const panel of els.pagePanels) {
    const isActive = panel.dataset.pagePanel === target;
    panel.hidden = !isActive;
    panel.classList.toggle("active", isActive);
  }
  for (const button of els.pageButtons) {
    const isActive = button.dataset.pageTarget === target;
    button.classList.toggle("active", isActive);
    if (isActive) {
      button.setAttribute("aria-current", "page");
    } else {
      button.removeAttribute("aria-current");
    }
  }
}

function setCurrentWorkLoading(isLoading, message = "Working...") {
  els.currentWorkPanel.classList.toggle("is-working", isLoading);
  els.currentWorkLoader.hidden = !isLoading;
  if (message) {
    els.currentWorkLoadingText.textContent = message;
  }
}

function recordActivity(message) {
  const time = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  activityLog = [`${time} ${message}`, ...activityLog].slice(0, 4);
  renderActivityLog();
}

function renderActivityLog() {
  if (!activityLog.length) {
    els.activityLog.innerHTML = "<li>Waiting for work.</li>";
    return;
  }
  els.activityLog.innerHTML = activityLog.map((item) => `<li>${escapeHtml(item)}</li>`).join("");
}

async function loadResumes() {
  renderResumes(await api("/api/master-resume/status"));
}

function renderResumes(status) {
  const resumes = status.resumes || [];
  els.resumeRows.innerHTML = "";
  if (!resumes.length) {
    els.resumeRows.innerHTML =
      '<tr><td colspan="5" class="muted">No resumes imported yet. Import one to enable package generation.</td></tr>';
    return;
  }
  for (const resume of resumes) {
    const isDefault = resume.id === status.default_resume_id;
    const row = document.createElement("tr");
    row.innerHTML = `
      <td><strong>${escapeHtml(resume.label || resume.id)}</strong><div class="muted">${escapeHtml(resume.filename || "")}</div></td>
      <td>${escapeHtml(resume.focus || "general")}</td>
      <td class="muted">${escapeHtml((resume.keywords || []).slice(0, 8).join(", "))}</td>
      <td>${escapeHtml(resume.imported_at || "")}</td>
      <td><div class="link-row">
        ${isDefault
          ? '<span class="status-pill status-ready_to_apply">Default</span>'
          : `<button type="button" data-resume-default="${escapeHtml(resume.id)}">Set Default</button>`}
        <button type="button" class="danger" data-resume-delete="${escapeHtml(resume.id)}">Delete</button>
      </div></td>
    `;
    els.resumeRows.append(row);
  }
}

async function importResume(event) {
  const file = event.target.files && event.target.files[0];
  if (!file) {
    return;
  }
  const body = new FormData();
  body.append("file", file);
  await api("/api/master-resume/import", { method: "POST", body });
  recordActivity(`Imported resume ${file.name}`);
  toast(`Imported ${file.name}`);
  await loadResumes();
  event.target.value = "";
}

async function setDefaultResume(resumeId) {
  const status = await api("/api/master-resume/default", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ resume_id: resumeId }),
  });
  renderResumes(status);
  toast("Default resume updated");
}

async function deleteResume(resumeId) {
  if (!window.confirm("Delete this saved resume?")) {
    return;
  }
  const status = await api(`/api/master-resume/${encodeURIComponent(resumeId)}`, { method: "DELETE" });
  renderResumes(status);
  recordActivity("Deleted saved resume");
  toast("Resume deleted");
}

function openDocumentValue(value) {
  if (!value) {
    toast("No link or path saved");
    return;
  }
  const target = normalizeDocumentTarget(value);
  window.open(target, "_blank", "noopener,noreferrer");
}

function normalizeDocumentTarget(value) {
  const trimmed = value.trim();
  if (/^https?:\/\//i.test(trimmed) || /^file:\/\//i.test(trimmed)) {
    return trimmed;
  }
  if (trimmed.startsWith("/workspace/")) {
    return trimmed;
  }
  if (trimmed.startsWith("/")) {
    return `file://${encodeURI(trimmed)}`;
  }
  return trimmed;
}

function downloadDocumentValue(value) {
  if (!value) {
    toast("No link or path saved");
    return;
  }
  const target = normalizeDocumentTarget(value);
  const link = document.createElement("a");
  link.href = target;
  link.download = fileNameFromPath(value);
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  link.click();
}

function fileNameFromPath(value) {
  const trimmed = value.trim();
  const path = trimmed.split("?")[0].split("#")[0];
  const filename = path.split("/").filter(Boolean).pop();
  return filename || "document";
}

function formatStatus(status) {
  if (status === "ready_to_apply") {
    return "Ready to Apply";
  }
  return String(status || "wishlist")
    .replace(/_/g, " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

async function copyEmailDraft() {
  const value = els.emailPreview.value;
  if (!value || value === "Not generated yet.") {
    toast("No email draft yet");
    return;
  }
  await navigator.clipboard.writeText(value);
  toast("Email copied");
}

async function copyDocumentPath(fieldName) {
  const value = els.applicationForm.elements[fieldName].value;
  if (!value) {
    toast("No path saved");
    return;
  }
  await navigator.clipboard.writeText(value);
  toast("Path copied");
}

function handleDocumentAction(event) {
  const openButton = event.target.closest("[data-open-value]");
  if (openButton) {
    event.stopPropagation();
    openDocumentValue(openButton.dataset.openValue);
    return;
  }

  const documentButtonEl = event.target.closest("[data-document]");
  if (documentButtonEl) {
    openDocumentValue(els.applicationForm.elements[documentButtonEl.dataset.document].value);
    return;
  }

  const downloadButton = event.target.closest("[data-download]");
  if (downloadButton) {
    downloadDocumentValue(els.applicationForm.elements[downloadButton.dataset.download].value);
    return;
  }

  const copyButton = event.target.closest("[data-copy]");
  if (copyButton) {
    copyDocumentPath(copyButton.dataset.copy).catch((error) => toast(error.message));
    return;
  }

  const defaultResumeButton = event.target.closest("[data-resume-default]");
  if (defaultResumeButton) {
    setDefaultResume(defaultResumeButton.dataset.resumeDefault).catch((error) => toast(error.message));
    return;
  }

  const deleteResumeButton = event.target.closest("[data-resume-delete]");
  if (deleteResumeButton) {
    deleteResume(deleteResumeButton.dataset.resumeDelete).catch((error) => toast(error.message));
  }
}

async function exportApplications() {
  const exported = await api("/api/tracker/applications/export");
  const data = JSON.stringify(exported, null, 2);
  const url = URL.createObjectURL(new Blob([data], { type: "application/json" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = `job-applications-${new Date().toISOString().slice(0, 10)}.json`;
  link.click();
  URL.revokeObjectURL(url);
}

async function importApplications(event) {
  const file = event.target.files && event.target.files[0];
  if (!file) {
    return;
  }
  const parsed = JSON.parse(await file.text());
  const payload = Array.isArray(parsed) ? { applications: parsed } : parsed;
  await api("/api/tracker/applications/import", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  selectedId = "";
  resetForm();
  recordActivity("Imported application records");
  toast("Applications imported");
  await loadApplications();
  event.target.value = "";
}

function clearFilters() {
  els.filterForm.reset();
  loadApplications().catch((error) => showServiceError(error));
}

async function clearWorkspace() {
  const confirmed = window.confirm("Clear all resumes, applications, generated documents, and local workspace files?");
  if (!confirmed) {
    return;
  }
  els.clearWorkspaceButton.disabled = true;
  try {
    await api("/api/workspace", { method: "DELETE" });
    applications = [];
    selectedId = "";
    workingApplication = null;
    processingWishlist = false;
    activityLog = [];
    els.filterForm.reset();
    els.applicationForm.reset();
    els.applicationForm.elements.status.value = "wishlist";
    els.applicationForm.elements.id.value = "";
    els.detailTitle.textContent = "New application";
    els.detailSubtitle.textContent = "Create a record or select an existing row.";
    els.deleteButton.disabled = true;
    setCurrentWorkLoading(false);
    renderStats();
    renderTable();
    renderBoard();
    renderCurrentWork(null);
    showPage("overview");
    recordActivity("Workspace cleared");
    els.serviceStatus.textContent = "Workspace cleared";
    toast("Workspace cleared");
    await loadApplications({ processWishlist: false });
  } finally {
    els.clearWorkspaceButton.disabled = false;
  }
}

async function testAi() {
  els.testAiButton.disabled = true;
  els.serviceStatus.textContent = "Testing AI...";
  recordActivity("Testing AI provider");
  try {
    const result = await api("/api/doctor/ai");
    const target = [result.model, result.base_url].filter(Boolean).join(" at ");
    const message =
      result.status === "ok"
        ? `AI ready: ${target}`
        : `AI check failed: ${target || "provider"} - ${result.message || "provider unavailable"}`;
    els.serviceStatus.textContent = message;
    recordActivity(message);
    toast(message);
  } finally {
    els.testAiButton.disabled = false;
  }
}

function showServiceError(error) {
  els.serviceStatus.textContent = "Start Docker service";
  toast(error.message);
}

function toast(message) {
  window.clearTimeout(toastTimer);
  els.toast.textContent = message;
  els.toast.classList.add("visible");
  toastTimer = window.setTimeout(() => els.toast.classList.remove("visible"), 2200);
}

function escapeHtml(value) {
  return String(value || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

els.filterForm.addEventListener("input", () => loadApplications().catch((error) => showServiceError(error)));
els.filterForm.addEventListener("change", () => loadApplications().catch((error) => showServiceError(error)));
els.applicationForm.addEventListener("submit", (event) => saveApplication(event).catch((error) => toast(error.message)));
els.deleteButton.addEventListener("click", () => deleteApplication().catch((error) => toast(error.message)));
els.testAiButton.addEventListener("click", () => testAi().catch((error) => showServiceError(error)));
els.newApplicationButton.addEventListener("click", resetForm);
els.processWishlistButton.addEventListener("click", () => processWishlistRecords().catch((error) => toast(error.message)));
els.clearFiltersButton.addEventListener("click", clearFilters);
els.clearWorkspaceButton.addEventListener("click", () => clearWorkspace().catch((error) => toast(error.message)));
els.exportButton.addEventListener("click", () => exportApplications().catch((error) => toast(error.message)));
els.importInput.addEventListener("change", (event) => importApplications(event).catch((error) => toast(error.message)));
document.addEventListener("click", handleDocumentAction);

for (const button of els.pageButtons) {
  button.addEventListener("click", () => {
    showPage(button.dataset.pageTarget);
    if (button.dataset.pageTarget === "resumes") {
      loadResumes().catch((error) => toast(error.message));
    }
  });
}

els.resumeImportInput.addEventListener("change", (event) => importResume(event).catch((error) => toast(error.message)));
els.copyEmailButton.addEventListener("click", () => copyEmailDraft().catch((error) => toast(error.message)));
els.tableViewButton.addEventListener("click", () => setApplicationsView("table"));
els.boardViewButton.addEventListener("click", () => setApplicationsView("board"));

for (const option of document.querySelectorAll("select[name='status'] option")) {
  if (option.value && !statuses.includes(option.value)) {
    option.remove();
  }
}

loadApplications({ processWishlist: false }).catch((error) => showServiceError(error));
