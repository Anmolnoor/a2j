function cssEscape(value) {
  if (window.CSS && typeof window.CSS.escape === "function") {
    return window.CSS.escape(value);
  }
  return String(value).replace(/[^a-zA-Z0-9_-]/g, "\\$&");
}

function selectorForField(element, index) {
  if (element.id) {
    return `#${cssEscape(element.id)}`;
  }
  if (element.name) {
    return `${element.tagName.toLowerCase()}[name="${cssEscape(element.name)}"]`;
  }
  element.dataset.jobAssistantIndex = String(index);
  return `[data-job-assistant-index="${index}"]`;
}

function labelForField(element) {
  if (element.id) {
    const label = document.querySelector(`label[for="${cssEscape(element.id)}"]`);
    if (label && label.innerText.trim()) {
      return label.innerText.trim();
    }
  }
  const closestLabel = element.closest("label");
  if (closestLabel && closestLabel.innerText.trim()) {
    return closestLabel.innerText.trim();
  }
  return (
    element.getAttribute("aria-label") ||
    element.getAttribute("placeholder") ||
    element.getAttribute("name") ||
    "Application field"
  );
}

function visibleText() {
  const source = document.querySelector("main") || document.body;
  return (source.innerText || "").replace(/\s+/g, " ").trim().slice(0, 12000);
}

function detectCompany() {
  const siteName = document.querySelector('meta[property="og:site_name"]');
  if (siteName && siteName.content) {
    return siteName.content;
  }
  return window.location.hostname.replace(/^www\./, "");
}

function detectRole() {
  const heading = document.querySelector("h1");
  if (heading && heading.innerText.trim()) {
    return heading.innerText.trim();
  }
  return document.title || "Unknown role";
}

function capturePage() {
  const controls = Array.from(
    document.querySelectorAll(
      'textarea, select, input:not([type="hidden"]):not([type="submit"]):not([type="button"]):not([type="file"])'
    )
  );
  const fields = controls.map((element, index) => ({
    selector: selectorForField(element, index),
    label: labelForField(element),
    type: element.tagName.toLowerCase() === "input" ? element.type || "text" : element.tagName.toLowerCase()
  }));

  return {
    url: window.location.href,
    company: detectCompany(),
    role: detectRole(),
    description: visibleText(),
    fields,
    questions: fields.map((field) => field.label).filter(Boolean)
  };
}

function insertAnswer(selector, answer) {
  const element = document.querySelector(selector);
  if (!element) {
    return { ok: false, error: "field_not_found" };
  }

  element.focus();
  if (element.isContentEditable) {
    element.innerText = answer;
  } else {
    element.value = answer;
  }
  element.dispatchEvent(new Event("input", { bubbles: true }));
  element.dispatchEvent(new Event("change", { bubbles: true }));
  return { ok: true };
}

if (!window.__jobAssistantLoaded) {
  window.__jobAssistantLoaded = true;
  chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
    if (message.type === "capture-page") {
      sendResponse({ ok: true, page: capturePage() });
      return true;
    }
    if (message.type === "insert-answer") {
      sendResponse(insertAnswer(message.selector, message.answer));
      return true;
    }
    return false;
  });
}
