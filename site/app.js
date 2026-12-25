const TRACKS = {
  canteen: {
    subtitle: "Active KPPP tenders for running canteens, cafés, messes, and hotels — excluding supplies & civil works.",
    types: ["Canteen", "Café / Stall", "Hotel / Guest House", "Mess / Catering"],
  },
  it: {
    subtitle: "Active KPPP tenders for software/AI builds, IT/AI consulting, and software/AI security — excluding hardware & networking.",
    types: ["Software & AI Build", "AI & IT Consulting", "Software & AI Security"],
  },
  training: {
    subtitle: "Courses and workshops teaching AI, machine learning and generative AI skills.",
    types: ["AI Training"],
  },
  workshops: {
    subtitle: "Government workshops, skills programmes and training for public employees and communities.",
    types: ["Government Workshops"],
  },
  surveys: {
    subtitle: "Field studies, crop mapping, GIS and technical survey consulting.",
    types: ["Surveys"],
  },
};

const state = { easy: false, track: "canteen", tenders: [], selectedId: null, docsCache: {}, docQuery: "" };

const fmtINR = (v) => (v == null ? "Refer NIT" : "₹" + Number(v).toLocaleString("en-IN"));
const fmtSize = (kb) => (!kb ? "" : kb >= 1024 ? `${(kb / 1024).toFixed(1)} MB` : `${kb} KB`);

const daysLeft = (isoDate) => {
  if (!isoDate) return null;
  const diff = (new Date(isoDate + "T23:59:59+05:30") - new Date()) / 86400000;
  return Math.floor(diff);
};

const esc = (s) =>
  String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

function highlight(text, query) {
  const safe = esc(text);
  if (!query) return safe;
  const re = new RegExp(`(${query.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")})`, "gi");
  return safe.replace(re, "<mark>$1</mark>");
}

const entryChecks = [
  ["Turnover", /turn\s*over|annual revenue/i],
  ["Experience", /experience|similar (work|project|nature)|work order|completion certificate|past performance|years? of existence/i],
  ["Certifications", /cert[- ]?in|\biso\b|empanel|accredit|fssai|licen[cs]e|small scale industries/i],
  ["Financial capacity", /liquid assets?|line of credit|solvency|net worth|bank guarantee|working capital/i],
  ["Specialist team", /key (experts?|personnel)|team leader|qualified staff|resource persons?|senior engineers?|structural engineers?|team composition\b/i],
];

function assessEntry(t) {
  const terms = (t.eligibility || []).join(" ");
  const flags = entryChecks.filter(([, pattern]) => pattern.test(terms)).map(([name]) => name);
  const documents = (t.eligibility || []).slice(-t.checklist_count);
  const specific = documents.some(doc => doc.trim() && !/^(?:all )?(?:documents? )?(?:upload )?as per|^refer (?:to )?(?:the )?tender/i.test(doc.trim()));
  const known = Boolean(t.criteria_at && t.checklist_count && specific && Number.isFinite(t.emd_inr));
  const label = known ? (flags.length ? "Check " + flags.join(" · ") : "No common barriers detected")
                      : "Unranked · Incomplete checklist or EMD";
  return {known, flags, label};
}

function compareEntry(a, b) {
  const x = a.screening, y = b.screening;
  if (x.known !== y.known) return x.known ? -1 : 1;
  if (x.known) {
    const diff = x.flags.length - y.flags.length || a.emd_inr - b.emd_inr;
    if (diff) return diff;
  }
  return a.bid_submission_end_date.localeCompare(b.bid_submission_end_date);
}

function screeningNote(t) {
  if (!state.easy) return "";
  return `<p class="screening ${t.screening.known ? "" : "unknown"}">${esc(t.screening.label)}</p>`;
}

function getTrackTenders() {
  if (state.easy) return state.tenders;
  const allowed = new Set(TRACKS[state.track].types);
  return state.tenders.filter((t) => allowed.has(t.facility_type));
}

function populateTrackFilters() {
  const trackCfg = state.easy ? {
    subtitle: "Screening tenders across all five categories for lower entry requirements.",
    types: Object.values(TRACKS).flatMap(t => t.types),
  } : TRACKS[state.track];
  document.getElementById("track-subtitle").textContent = trackCfg.subtitle;

  const facSel = document.getElementById("facility");
  facSel.innerHTML = `<option value="">All Types</option>` + trackCfg.types.map((t) => `<option value="${esc(t)}">${esc(t)}</option>`).join("");

  const distSel = document.getElementById("district");
  const districts = [...new Set(getTrackTenders().map((t) => t.district).filter(Boolean))].sort();
  distSel.innerHTML = `<option value="">All Districts</option>` + districts.map((d) => `<option value="${esc(d)}">${esc(d)}</option>`).join("");
}

function setTrack(track) {
  state.track = track;
  state.selectedId = null;
  const slider = document.querySelector(".track-slider");
  slider.hidden = state.easy;
  document.getElementById("easy-note").hidden = !state.easy;
  for (const id of ["search", "closing", "max-emd"]) document.getElementById(id).value = "";
  slider.querySelectorAll(".slider-btn").forEach((btn) => {
    const active = btn.dataset.track === track;
    const count = state.tenders.filter(t => TRACKS[btn.dataset.track].types.includes(t.facility_type)).length;
    btn.dataset.count = count;
    btn.classList.toggle("active", active);
    btn.setAttribute("aria-selected", String(active));
  });
  populateTrackFilters();
  render();
}

function getFiltered() {
  const q = document.getElementById("search").value.trim().toLowerCase();
  const fac = document.getElementById("facility").value;
  const dist = document.getElementById("district").value;
  const maxDays = Number(document.getElementById("closing").value) || 0;
  const maxEmd = Number(document.getElementById("max-emd").value) || 0;

  return getTrackTenders().filter((t) => {
    if (fac && t.facility_type !== fac) return false;
    if (dist && t.district !== dist) return false;
    if (maxDays) {
      const d = daysLeft(t.bid_submission_end_date);
      if (d == null || d < 0 || d > maxDays) return false;
    }
    if (maxEmd && t.emd_inr != null && t.emd_inr > maxEmd) return false;
    if (q) {
      const hay = [
        t.tender_id, t.title, t.department, t.district, t.commercial_model, t.nit_highlights,
        ...(t.eligibility || []), ...(t.attachments || []).map((a) => a.name),
      ].join(" ").toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });
}

async function loadTenderDocs(t) {
  if (window.portalData) return window.portalData[t.docs_file]?.documents || t.attachments || [];
  if (!t.docs_file) return t.attachments || [];
  if (state.docsCache[t.tender_id]) return state.docsCache[t.tender_id];
  try {
    const res = await fetch(t.docs_file);
    if (!res.ok) throw new Error(res.status);
    const data = await res.json();
    state.docsCache[t.tender_id] = data.documents || [];
  } catch {
    state.docsCache[t.tender_id] = t.attachments || [];
  }
  return state.docsCache[t.tender_id];
}

function buildBrief(t, docs) {
  const docLines = (docs || []).map((d) => {
    const snippet = d.extracted_text ? `\n  Excerpt: ${d.extracted_text}` : "";
    return `- [${d.doc_type || "Doc"}] ${d.name} (${fmtSize(d.size_kb)})${snippet}`;
  });
  return [
    `Tender ID: ${t.tender_id}`,
    `Title: ${t.title}`,
    `Department: ${t.department} (${t.district})`,
    `Type: ${t.facility_type} | Category: ${t.category}`,
    `Commercial Model: ${t.commercial_model}`,
    `Estimated Value: ${fmtINR(t.estimated_value_inr)} | EMD: ${fmtINR(t.emd_inr)} | Tender Fee: ${fmtINR(t.tender_fee_inr)}`,
    `Dates: Published ${t.published_date || "N/A"} | Pre-bid ${t.pre_bid_date || "N/A"} | Closing ${t.bid_submission_end_date || "N/A"}`,
    `Eligibility:\n${(t.eligibility || []).map((e) => `- ${e}`).join("\n") || "- Refer NIT"}`,
    `NIT Highlights: ${t.nit_highlights || "Refer NIT"}`,
    `Attached Documents:\n${docLines.join("\n") || "- None listed"}`,
    `Official Portal: ${t.portal_url}`,
  ].join("\n");
}

function renderDocsList(docs, query) {
  const container = document.getElementById("doc-list");
  if (!container) return;
  const q = query.trim().toLowerCase();
  const visible = q
    ? docs.filter((d) => `${d.name} ${d.doc_type} ${d.extracted_text || ""}`.toLowerCase().includes(q))
    : docs;

  if (!visible.length) {
    container.innerHTML = `<p class="empty-hint" style="font-size:0.82rem;">No attached document matches "${esc(query)}".</p>`;
    return;
  }

  container.innerHTML = visible
    .map((d) => {
      const text = d.extracted_text || "";
      const body = q
        ? `<p class="doc-snippet">${highlight(text, query.trim())}</p>`
        : text
          ? `<details><summary>View extracted text</summary><p class="doc-snippet">${esc(text)}</p></details>`
          : "";
      return `
        <div class="doc-item">
          <div class="doc-row">
            <div class="doc-title">
              <span class="doc-type">${esc(d.doc_type || "Doc")}</span>
              <span>${esc(d.name)}</span>
              <span class="doc-size">${esc(fmtSize(d.size_kb))}</span>
            </div>
            <a class="doc-link" href="${esc(d.download_url || "https://kppp.karnataka.gov.in")}" target="_blank" rel="noopener">Download ↗</a>
          </div>
          ${body}
        </div>`;
    })
    .join("");
}

async function renderDetail(t) {
  const pane = document.getElementById("detail-pane");
  if (!t) {
    pane.innerHTML = `<p class="empty-hint">Select a tender to inspect bidding requirements, attached documents, dates, and copy a structured brief for deeper Q&amp;A.</p>`;
    return;
  }
  state.docQuery = "";
  const elig = (t.eligibility || []).map((e) => `<li>${esc(e)}</li>`).join("") || "<li>Refer official NIT document</li>";
  pane.innerHTML = `
    <div class="card-head">
      <span class="tag">${esc(t.facility_type)}</span>
      <span class="deadline">${esc(t.tender_id)}</span>
    </div>
    <h2>${esc(t.title)}</h2>
    <div class="card-sub">${esc(t.department)} · ${esc(t.district)}</div>
    <div class="detail-grid">
      <div><span>Estimated Value</span><strong>${esc(fmtINR(t.estimated_value_inr))}</strong></div>
      <div><span>EMD</span><strong>${esc(fmtINR(t.emd_inr))}</strong></div>
      <div><span>Tender Fee</span><strong>${esc(fmtINR(t.tender_fee_inr))}</strong></div>
      <div><span>Closing Date</span><strong>${esc(t.bid_submission_end_date || "Refer NIT")}</strong></div>
      <div><span>Pre-Bid Date</span><strong>${esc(t.pre_bid_date || "Refer NIT")}</strong></div>
      <div><span>Commercial Model</span><strong>${esc(t.commercial_model)}</strong></div>
    </div>
    ${screeningNote(t)}
    <h3>Eligibility &amp; Statutory Requirements</h3>
    ${t.criteria_at ? `<p class="card-sub">KPPP checklist checked ${esc(t.criteria_at.slice(0,10))}. Confirm mandatory and optional documents in the notice.</p>` : ""}
    <ul>${elig}</ul>
    <h3>NIT Highlights</h3>
    <p style="font-size:0.88rem;margin:0.3rem 0 0;">${esc(t.nit_highlights || "Refer official NIT document.")}</p>
    <h3>Attached Documents (<span id="doc-count">…</span>)</h3>
    <input id="doc-search" class="doc-search" type="search" placeholder="Search inside attached docs (e.g. menu, electricity, CERT-In, OWASP)…" />
    <div id="doc-list" class="doc-list"><p class="empty-hint" style="font-size:0.82rem;">Loading documents…</p></div>
    <div class="actions">
      <a class="btn btn-primary" href="${esc(t.portal_url)}" target="_blank" rel="noopener">Open on KPPP ↗</a>
      <button class="btn" id="copy-brief">Copy Tender Brief</button>
    </div>
  `;

  const docs = await loadTenderDocs(t);
  if (state.selectedId !== t.tender_id) return;
  document.getElementById("doc-count").textContent = String(docs.length);
  renderDocsList(docs, "");

  document.getElementById("doc-search").addEventListener("input", (ev) => {
    state.docQuery = ev.target.value;
    renderDocsList(docs, state.docQuery);
  });
  document.getElementById("copy-brief").addEventListener("click", async (ev) => {
    await navigator.clipboard.writeText(buildBrief(t, docs));
    ev.target.textContent = "Copied!";
    setTimeout(() => (ev.target.textContent = "Copy Tender Brief"), 1500);
  });
}

function render() {
  const trackTotal = getTrackTenders().length;
  const list = getFiltered();
  if (state.easy) list.sort(compareEntry);
  document.getElementById("result-count").textContent = `Showing ${list.length} of ${trackTotal} active tenders`;
  if (state.easy) {
    document.getElementById("result-count").textContent +=
      " · " + list.filter(t => t.screening.known).length + " ranked";
  }
  const container = document.getElementById("tender-list");
  if (!list.length) {
    container.innerHTML = `<p class="empty-hint">No matching listings in the current index. <a href="https://kppp.karnataka.gov.in/" target="_blank" rel="noopener">Check KPPP ↗</a></p>`;
    renderDetail(null);
    return;
  }
  if (!list.some((t) => t.tender_id === state.selectedId)) {
    state.selectedId = list[0].tender_id;
  }
  container.innerHTML = list
    .map((t) => {
      const d = daysLeft(t.bid_submission_end_date);
      const leftLabel = d == null ? "" : d === 0 ? "Closes today" : `${d}d left`;
      const docCount = (t.attachments || []).length;
      return `
        <article class="card ${t.tender_id === state.selectedId ? "active" : ""}" data-id="${esc(t.tender_id)}">
          <div class="card-head">
            <span class="tag">${esc(t.facility_type)}</span>
            <span class="deadline">${esc(t.bid_submission_end_date)} ${leftLabel ? `(${leftLabel})` : ""}</span>
          </div>
          <h2>${esc(t.title)}</h2>
          <div class="card-sub">${esc(t.department)} · ${esc(t.district)}</div>
          ${screeningNote(t)}
          <div class="kpis">
            <span><strong>EMD:</strong> ${esc(fmtINR(t.emd_inr))}</span>
            <span><strong>Value:</strong> ${esc(fmtINR(t.estimated_value_inr))}</span>
            ${docCount ? `<span><strong>Docs:</strong> ${docCount}</span>` : ""}
          </div>
        </article>`;
    })
    .join("");

  container.querySelectorAll(".card").forEach((el) => {
    el.addEventListener("click", () => {
      state.selectedId = el.dataset.id;
      render();
    });
  });
  renderDetail(list.find((t) => t.tender_id === state.selectedId));
}

async function init() {
  const data = window.portalData?.["data/tenders.json"] ?? await (await fetch("data/tenders.json")).json();
  const today = new Date(Date.now() + 330 * 60000).toISOString().slice(0, 10);
  state.tenders = (data.tenders || []).filter(t => t.bid_submission_end_date >= today);
  state.tenders.forEach(t => { t.screening = assessEntry(t); });
  const toggle = document.getElementById("easy-first");
  toggle.checked = false;
  toggle.addEventListener("change", () => {
    state.easy = toggle.checked;
    setTrack(state.track);
  });
  const feeds = Object.entries(data.feeds || {}).map(([name, status]) => name + " " + status).join(" · ");
  const badge = data.source_mode === "sample" ? `<span class="badge-sample">Sample Data</span>` : "";
  document.getElementById("meta-info").innerHTML = `Last check ${esc(data.updated_at?.slice(0,16).replace("T", " ") || "n/a")} IST${badge}<br>${esc(feeds)}`;

  document.querySelectorAll(".slider-btn").forEach((btn) =>
    btn.addEventListener("click", () => setTrack(btn.dataset.track))
  );
  ["search", "facility", "district", "closing", "max-emd"].forEach((id) =>
    document.getElementById(id).addEventListener("input", render)
  );
  setTrack("canteen");
}

init();
