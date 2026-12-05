// --- DOM refs ---
const promptEl      = document.getElementById("prompt");
const sendBtn       = document.getElementById("send-btn");
const pickerEl      = document.getElementById("model-picker");
const resultsEl     = document.getElementById("results");
const combineToggle = document.getElementById("combine-toggle");
const combinedSec   = document.getElementById("combined-section");
const combinedBody  = document.getElementById("combined-body");
const emptyStateEl  = document.getElementById("empty-state");

let models = [];

// --- Safely escape HTML to prevent injection ---
function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

// --- Load models and render checkboxes ---
async function loadModels() {
  const resp = await fetch("/models");
  models = await resp.json();
  pickerEl.innerHTML = "";
  models.forEach(m => {
    const lbl = document.createElement("label");
    const cb  = document.createElement("input");
    cb.type = "checkbox";
    cb.value = m.id;
    cb.checked = m.free;
    cb.addEventListener("change", () => lbl.classList.toggle("checked", cb.checked));
    lbl.appendChild(cb);
    const dot = document.createElement("span");
    dot.className = "status-dot " + (m.key_ok ? "ok" : "missing");
    lbl.appendChild(dot);
    lbl.appendChild(document.createTextNode(m.name));
    if (!m.key_ok) {
      const badge = document.createElement("span");
      badge.className = "badge-missing";
      badge.textContent = "key missing";
      lbl.appendChild(badge);
    }
    if (cb.checked) lbl.classList.add("checked");
    pickerEl.appendChild(lbl);
  });
}

// --- Build a spinner card for a model ---
function spinnerCard(modelId) {
  const name = escapeHtml((models.find(m => m.id === modelId) || {}).name || modelId);
  return `<div class="card" data-model="${escapeHtml(modelId)}">
    <div class="card-header"><span class="model-name">${name}</span><span class="elapsed">…</span></div>
    <div class="card-body"><div class="spinner"></div></div>
  </div>`;
}

// --- Copy text to clipboard ---
function copyText(btn) {
  const body = btn.closest(".card, .combined-section").querySelector(".card-body");
  if (!body) return;
  navigator.clipboard.writeText(body.textContent).then(() => {
    btn.textContent = "Copied!";
    setTimeout(() => { btn.textContent = "Copy"; }, 1500);
  });
}

// --- Fill a card with the result ---
function fillCard(r, fastestModel) {
  const card = resultsEl.querySelector(`.card[data-model="${CSS.escape(r.model)}"]`);
  if (!card) return;
  const body = card.querySelector(".card-body");
  const header = card.querySelector(".card-header");
  const elapsed = card.querySelector(".elapsed");
  elapsed.textContent = r.time + "s";
  if (r.error) {
    body.textContent = "⚠ " + r.error;
    body.classList.add("error");
  } else {
    body.innerHTML = DOMPurify.sanitize(marked.parse(r.answer));
    if (fastestModel && r.model === fastestModel) {
      const badge = document.createElement("span");
      badge.className = "fastest-badge";
      badge.textContent = "fastest";
      header.appendChild(badge);
    }
    // Add copy button.
    const copyBtn = document.createElement("button");
    copyBtn.className = "copy-btn";
    copyBtn.textContent = "Copy";
    copyBtn.onclick = () => copyText(copyBtn);
    header.appendChild(copyBtn);

    const words = r.answer.trim() ? r.answer.trim().split(/\s+/).length : 0;
    const footer = document.createElement("div");
    footer.className = "card-footer";
    footer.textContent = `${words} words · ${r.time}s`;
    card.appendChild(footer);
  }
}

// --- Send prompt ---
async function send() {
  const prompt = promptEl.value.trim();
  if (!prompt) return;

  const selected = [...pickerEl.querySelectorAll("input:checked")].map(cb => cb.value);
  if (!selected.length) { alert("Select at least one model."); return; }

  // Hide empty state and show spinners.
  if (emptyStateEl) emptyStateEl.classList.add("hidden");
  resultsEl.innerHTML = selected.map(spinnerCard).join("");
  combinedSec.classList.add("hidden");
  combinedBody.textContent = "";
  combinedBody.classList.remove("error");
  sendBtn.disabled = true;

  try {
    const resp = await fetch("/ask", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({ prompt, models: selected, combine: combineToggle.checked }),
    });
    const data = await resp.json();
    if (data.error) { alert(data.error); return; }

    // Fill cards.
    const results = data.results || [];
    const fastest = results
      .filter(r => !r.error && typeof r.time === "number")
      .sort((a, b) => a.time - b.time)[0];
    const fastestModel = fastest ? fastest.model : null;
    results.forEach(r => fillCard(r, fastestModel));

    // Combined answer.
    if (data.combined) {
      combinedSec.classList.remove("hidden");
      if (data.combined.error) {
        combinedBody.textContent = "⚠ " + data.combined.error;
        combinedBody.classList.add("error");
      } else {
        combinedBody.innerHTML = DOMPurify.sanitize(marked.parse(data.combined.answer));
        // Add copy button to combined section.
        const existing = combinedSec.querySelector(".copy-btn");
        if (!existing) {
          const copyBtn = document.createElement("button");
          copyBtn.className = "copy-btn";
          copyBtn.textContent = "Copy";
          copyBtn.onclick = () => copyText(copyBtn);
          combinedSec.querySelector("h2").appendChild(copyBtn);
        }
      }
    }
  } catch (err) {
    alert("Request failed: " + err.message);
  } finally {
    sendBtn.disabled = false;
  }
}

sendBtn.addEventListener("click", send);
promptEl.addEventListener("keydown", e => {
  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); }
});

document.querySelectorAll(".example-chip").forEach(chip => {
  chip.addEventListener("click", () => {
    promptEl.value = chip.textContent;
    promptEl.focus();
  });
});

loadModels();
