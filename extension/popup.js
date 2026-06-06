const API_BASE = "http://127.0.0.1:8765";

const statusEl = document.getElementById("status");
const addJobButton = document.getElementById("addJobToWishlist");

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

async function addCurrentJobToWishlist() {
  addJobButton.disabled = true;
  addJobButton.textContent = "Working...";
  setStatus("Capturing job page");

  try {
    const tab = await currentTab();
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

async function boot() {
  try {
    await api("/health");
    await currentTab();
    setStatus("Service ready");
  } catch (_error) {
    setStatus("Start Docker service");
  }
}

addJobButton.addEventListener("click", () => addCurrentJobToWishlist());

boot();
