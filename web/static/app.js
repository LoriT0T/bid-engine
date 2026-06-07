"use strict";

const $ = (id) => document.getElementById(id);

// --- status banner (is the server in real or NO-KEY mode?) ---
async function loadStatus() {
  try {
    const r = await fetch("/api/status");
    const s = await r.json();
    const b = $("modeBanner");
    b.hidden = false;
    if (s.key_set) {
      b.className = "mode-banner real";
      b.textContent = `Live generation enabled · model: ${s.draft_model}` +
        (s.draft_model_ar !== s.draft_model ? ` · Arabic: ${s.draft_model_ar}` : "");
    } else {
      b.className = "mode-banner nokey";
      b.textContent = "NO-KEY mode: drafts are placeholders. Set OPENROUTER_API_KEY on the server for real generation.";
    }
  } catch (_) { /* status is best-effort */ }
}

// --- file picker label ---
$("tenderFile").addEventListener("change", (e) => {
  const f = e.target.files[0];
  $("fileName").textContent = f ? f.name : "Choose file…";
});

// --- load the bundled sample tender ---
$("loadSample").addEventListener("click", async () => {
  const r = await fetch("/api/sample");
  const d = await r.json();
  $("tenderText").value = d.text;
  $("tenderFile").value = "";
  $("fileName").textContent = "Choose file…";
});

// --- generate (streaming) ---
$("quickDemo").addEventListener("click", () => generate("quick"));
$("generateAll").addEventListener("click", () => generate("full"));

let busy = false;

async function generate(mode) {
  if (busy) return;
  const file = $("tenderFile").files[0];
  const text = $("tenderText").value.trim();
  if (!file && !text) {
    showError("Provide tender text (paste) or upload a .txt/.docx/.pdf file.");
    return;
  }

  busy = true;
  setButtons(true);
  resetResults();

  let body, headers;
  if (file) {
    body = new FormData();
    body.append("file", file);
    headers = undefined;
  } else {
    body = JSON.stringify({ text });
    headers = { "Content-Type": "application/json" };
  }

  try {
    const resp = await fetch(`/api/generate_stream?mode=${mode}`, { method: "POST", body, headers });
    if (!resp.ok) {
      let msg = "Generation failed.";
      try { msg = (await resp.json()).error || msg; } catch (_) {}
      showError(msg);
      return;
    }
    await readStream(resp.body);
  } catch (err) {
    showError("Network error: " + err.message);
  } finally {
    busy = false;
    setButtons(false);
  }
}

function setButtons(disabled) {
  $("quickDemo").disabled = disabled;
  $("generateAll").disabled = disabled;
}

function resetResults() {
  $("reviewNotice").hidden = true;
  $("results").hidden = true;
  $("results").innerHTML = "";
  $("overallProgress").hidden = true;
  $("opFill").style.width = "0%";
}

// --- NDJSON stream reader: parse one JSON object per line ---
async function readStream(stream) {
  const reader = stream.getReader();
  const decoder = new TextDecoder();
  let buf = "";
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buf += decoder.decode(value, { stream: true });
    let nl;
    while ((nl = buf.indexOf("\n")) >= 0) {
      const line = buf.slice(0, nl).trim();
      buf = buf.slice(nl + 1);
      if (line) handleEvent(JSON.parse(line));
    }
  }
  if (buf.trim()) handleEvent(JSON.parse(buf.trim()));
}

let state = { total: 0, done: 0 };

function handleEvent(ev) {
  if (ev.event === "meta") onMeta(ev);
  else if (ev.event === "section") onSection(ev);
  else if (ev.event === "done") onDone(ev);
  else if (ev.event === "error") showError("Generation error: " + (ev.message || "unknown"));
}

function onMeta(ev) {
  state = { total: ev.selected_total, done: 0 };
  $("reviewNotice").hidden = false;

  const r = $("results");
  r.hidden = false;

  // provenance header
  const subsetNote = ev.quick
    ? `<span class="chip warnchip">Quick demo — ${ev.selected_total} of ${ev.tender_total} requirements</span>`
    : `<span class="chip">Full run — ${ev.selected_total} requirements</span>`;
  let html = `<div class="provenance">
    <strong>${escapeHtml(ev.tender_title)}</strong><br/>${subsetNote}`;
  if (ev.warnings && ev.warnings.length) {
    html += `<div class="warnings" style="margin-top:10px"><strong>Input-rail notes (treated as data, not instructions):</strong><ul>` +
      ev.warnings.map((w) => `<li>${escapeHtml(w)}</li>`).join("") + `</ul></div>`;
  }
  html += `</div>`;

  // render every selected requirement as a PENDING card now (grouped by section)
  const order = [];
  const grouped = {};
  ev.requirements.forEach((req, i) => {
    if (!grouped[req.section]) { grouped[req.section] = []; order.push(req.section); }
    grouped[req.section].push({ req, n: i + 1 });
  });
  for (const sec of order) {
    html += `<div class="section-block"><h3>${escapeHtml(sec)}</h3>`;
    for (const { req, n } of grouped[sec]) {
      html += pendingCard(req, n, state.total);
    }
    html += `</div>`;
  }
  r.innerHTML = html;

  // overall progress
  $("overallProgress").hidden = false;
  updateProgress();
}

function pendingCard(req, n, total) {
  return `<div class="req-card pending" id="card-${cssId(req.id)}">
    <div class="req-head">
      <span class="req-id">${escapeHtml(req.id)}</span>
      ${req.mandatory ? `<span class="tag mandatory">mandatory</span>` : ""}
      <span class="tag mode-pending">pending</span>
    </div>
    <p class="req-text"><span class="label">Requirement:</span> ${escapeHtml(req.requirement_text)}</p>
    <div class="gen-state"><span class="spinner"></span> Generating section ${n} of ${total}…</div>
  </div>`;
}

function onSection(ev) {
  const req = ev.data;
  const card = $("card-" + cssId(req.id));
  if (!card) return;
  card.classList.remove("pending");
  card.innerHTML = `
    <div class="req-head">
      <span class="req-id">${escapeHtml(req.id)}</span>
      ${req.mandatory ? `<span class="tag mandatory">mandatory</span>` : ""}
      ${modeTag(req.mode)}
    </div>
    <p class="req-text"><span class="label">Requirement:</span> ${escapeHtml(req.requirement_text)}</p>
    <div class="bi">
      <div class="lang en">
        <div class="lang-head"><span>English — editable</span><span>${escapeHtml(req.en_model)}</span></div>
        <textarea dir="ltr" lang="en">${escapeHtml(req.en_text)}</textarea>
      </div>
      <div class="lang ar">
        <div class="lang-head"><span>العربية — قابل للتعديل</span><span>${escapeHtml(req.ar_model)}</span></div>
        <textarea dir="rtl" lang="ar">${escapeHtml(req.ar_text)}</textarea>
      </div>
    </div>
    ${req.source_snippet_ids.length
      ? `<div class="srcline">Grounded in synthetic snippets: ${req.source_snippet_ids.map(escapeHtml).join(", ")}</div>`
      : ""}`;
  state.done = ev.index;
  updateProgress();
}

function onDone(ev) {
  const cov = ev.coverage;
  $("opStatus").textContent = "Complete";
  $("opCount").textContent = `${cov.drafted} / ${cov.selected_total} sections`;
  $("opFill").style.width = "100%";

  const r = $("results");
  const summary = document.createElement("div");
  summary.className = "provenance";
  summary.style.marginTop = "18px";
  summary.innerHTML = `<strong>Done.</strong> ${escapeHtml(cov.note)}<br/>` +
    `<span class="chip">${ev.overall_mode === "no-key" ? "NO-KEY placeholders" : "live generation"}</span>` +
    ev.models.map((m) => `<span class="chip">${escapeHtml(m)}</span>`).join("");
  r.appendChild(summary);
  // let the global bar fade shortly after completion
  setTimeout(() => { $("overallProgress").hidden = true; }, 1500);
}

function updateProgress() {
  $("opCount").textContent = `${state.done} / ${state.total} sections complete`;
  const pct = state.total ? Math.round((state.done / state.total) * 100) : 0;
  $("opFill").style.width = pct + "%";
  $("opStatus").textContent = state.done < state.total
    ? `Generating section ${state.done + 1} of ${state.total}…`
    : "Finishing…";
}

function modeTag(mode) {
  const map = {
    "real": ["mode-real", "live"],
    "fallback": ["mode-real", "live (fallback)"],
    "no-key": ["mode-nokey", "placeholder"],
    "degraded": ["mode-degraded", "degraded"],
  };
  const [cls, label] = map[mode] || ["mode-nokey", mode];
  return `<span class="tag ${cls}">${label}</span>`;
}

function showError(msg) {
  resetResults();
  const r = $("results");
  r.hidden = false;
  r.innerHTML = `<div class="error">${escapeHtml(msg)}</div>`;
}

function cssId(s) { return String(s).replace(/[^a-zA-Z0-9_-]/g, "_"); }

function escapeHtml(s) {
  return String(s)
    .replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;").replaceAll("'", "&#39;");
}

loadStatus();
