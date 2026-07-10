const API_BASE = "http://127.0.0.1:8000";

const statusEl = document.getElementById("status");
const addJobButton = document.getElementById("addJobToWishlist");
const captureWishlistButton = document.getElementById("captureWishlist");
const loadAnswersButton = document.getElementById("loadAnswers");
const answersList = document.getElementById("answersList");

const TAB_LOAD_TIMEOUT_MS = 20000;
const SPA_SETTLE_DELAY_MS = 2000;

function setStatus(message) {
  statusEl.textContent = message;
}

async function api(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, options);
  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `Request failed: ${response.status}`);
  }
  return response.json();
}

async function currentTab() {
  const tabs = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tabs.length || !tabs[0].id) {
    throw new Error("No active tab");
  }
  return tabs[0];
}

async function ensureContentScript(tabId) {
  try {
    await chrome.scripting.executeScript({
      target: { tabId },
      files: ["content.js"],
    });
  } catch (_error) {
    throw new Error("Cannot access this page. Open the job posting in a regular tab and retry.");
  }
}

async function addCurrentJobToWishlist() {
  addJobButton.disabled = true;
  addJobButton.textContent = "Working...";
  setStatus("Capturing job page");

  try {
    const tab = await currentTab();
    await ensureContentScript(tab.id);
    const captured = await chrome.tabs.sendMessage(tab.id, { type: "capture-page" });
    if (!captured || !captured.ok) {
      throw new Error("Could not capture this page");
    }

    setStatus("Adding job to wishlist");
    const saved = await api("/api/application-workflows/wishlist", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ page: captured.page }),
    });
    if (saved.application_id) {
      await chrome.storage.local.set({ [tab.url]: saved.application_id });
    }

    const record = saved.record || {};
    setStatus("Preparing resume and cover letter");
    await api("/api/application-workflows/process-wishlist", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ template: "ats-basic" }),
    });
    setStatus(`Added to wishlist: ${record.company || "saved job"}`);
    addJobButton.textContent = "Add This Job to Wishlist";
  } catch (error) {
    setStatus(error.message);
    addJobButton.textContent = "Add This Job to Wishlist";
  } finally {
    addJobButton.disabled = false;
  }
}

function delay(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function waitForTabComplete(tabId, timeoutMs) {
  return new Promise((resolve, reject) => {
    let settled = false;
    const onUpdated = (updatedTabId, changeInfo) => {
      if (updatedTabId === tabId && changeInfo.status === "complete") {
        finish();
      }
    };
    const timer = setTimeout(() => finish(new Error("Timed out loading page")), timeoutMs);
    function finish(error) {
      if (settled) {
        return;
      }
      settled = true;
      chrome.tabs.onUpdated.removeListener(onUpdated);
      clearTimeout(timer);
      if (error) {
        reject(error);
      } else {
        resolve();
      }
    }
    chrome.tabs.onUpdated.addListener(onUpdated);
    chrome.tabs
      .get(tabId)
      .then((tab) => {
        if (tab && tab.status === "complete") {
          finish();
        }
      })
      .catch(() => {});
  });
}

async function captureRecordInTab(record) {
  const tab = await chrome.tabs.create({ url: record.applicationUrl, active: false });
  try {
    await waitForTabComplete(tab.id, TAB_LOAD_TIMEOUT_MS);
    await delay(SPA_SETTLE_DELAY_MS);
    await ensureContentScript(tab.id);
    const captured = await chrome.tabs.sendMessage(tab.id, { type: "capture-page" });
    if (!captured || !captured.ok) {
      throw new Error("Could not capture page");
    }
    await api("/api/application-workflows/wishlist", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ page: { ...captured.page, record_id: record.id } }),
    });
  } finally {
    try {
      await chrome.tabs.remove(tab.id);
    } catch (_error) {
      // tab already closed
    }
  }
}

async function captureWishlistInBrowser() {
  captureWishlistButton.disabled = true;
  setStatus("Fetching pending wishlist jobs");
  try {
    const pending = await api("/api/application-workflows/wishlist-pending");
    const records = pending.records || [];
    if (!records.length) {
      setStatus("No wishlist jobs with URLs to capture");
      return;
    }
    let captured = 0;
    const failures = [];
    for (let index = 0; index < records.length; index += 1) {
      setStatus(`Capturing ${index + 1} of ${records.length}...`);
      try {
        await captureRecordInTab(records[index]);
        captured += 1;
      } catch (error) {
        failures.push(`${records[index].id}: ${error.message}`);
      }
    }
    const summary = `Captured ${captured}, failed ${failures.length}`;
    setStatus(failures.length ? `${summary}. ${failures.join("; ")}` : summary);
  } catch (error) {
    setStatus(error.message);
  } finally {
    captureWishlistButton.disabled = false;
  }
}

async function applicationIdForTab(tab) {
  const stored = await chrome.storage.local.get(tab.url);
  return stored[tab.url] || "";
}

async function loadAnswers() {
  loadAnswersButton.disabled = true;
  try {
    const tab = await currentTab();
    const applicationId = await applicationIdForTab(tab);
    if (!applicationId) {
      setStatus("Add this job to the wishlist first");
      return;
    }
    const artifacts = await api(`/api/tracker/applications/${encodeURIComponent(applicationId)}/artifacts`);
    renderAnswers(artifacts.answers || [], tab);
  } catch (error) {
    setStatus(error.message);
  } finally {
    loadAnswersButton.disabled = false;
  }
}

function renderAnswers(answers, tab) {
  answersList.innerHTML = "";
  answersList.hidden = !answers.length;
  if (!answers.length) {
    setStatus("No answers yet. Wait for processing to finish, then retry.");
    return;
  }
  for (const answer of answers) {
    const item = document.createElement("li");
    const label = document.createElement("strong");
    label.textContent = answer.label || answer.field_id || "Application field";
    const text = document.createElement("p");
    text.textContent = answer.answer || "";
    const insertButton = document.createElement("button");
    insertButton.type = "button";
    insertButton.textContent = "Insert";
    insertButton.addEventListener("click", async () => {
      try {
        await ensureContentScript(tab.id);
        const result = await chrome.tabs.sendMessage(tab.id, {
          type: "insert-answer",
          selector: answer.selector,
          answer: answer.answer,
        });
        setStatus(result && result.ok ? `Inserted: ${label.textContent}` : "Field not found on this page");
      } catch (error) {
        setStatus(error.message);
      }
    });
    item.append(label, text, insertButton);
    answersList.append(item);
  }
  setStatus(`${answers.length} answer${answers.length === 1 ? "" : "s"} ready to insert`);
}

async function boot() {
  try {
    await api("/health");
    const tab = await currentTab();
    setStatus("Service ready");
    if (await applicationIdForTab(tab)) {
      await loadAnswers();
    }
  } catch (_error) {
    setStatus("Start Docker service");
  }
}

addJobButton.addEventListener("click", () => addCurrentJobToWishlist());
captureWishlistButton.addEventListener("click", () => captureWishlistInBrowser());
loadAnswersButton.addEventListener("click", () => loadAnswers());

boot();
