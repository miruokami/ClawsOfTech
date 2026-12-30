"use strict";

let appState = null;
let basket = [
  { product_id: "p_spekko_10", quantity: 1 },
  { product_id: "p_clover_milk_2", quantity: 2 },
  { product_id: "p_sunfoil_2", quantity: 1 },
];

const $ = (id) => document.getElementById(id);

function fmtRand(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "—";
  const num = Number(value);
  return Number.isInteger(num) ? `R${num}` : `R${num.toFixed(2)}`;
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text === null || text === undefined ? "" : String(text);
  return div.innerHTML;
}

let toastTimer = null;
function showToast(message, isError = false) {
  const banner = $("toastBanner");
  banner.textContent = message;
  banner.className = isError ? "toast error" : "toast";
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => banner.classList.add("hidden"), 4000);
}

async function api(url, options = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.error || `Request failed (${res.status})`);
  }
  return data;
}

/* ---------------- Tabs ---------------- */
function initTabs() {
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.dataset.tab;
      document.querySelectorAll(".tab-btn").forEach((b) => {
        const active = b === btn;
        b.classList.toggle("active", active);
        b.setAttribute("aria-selected", String(active));
      });
      document.querySelectorAll(".tab-panel").forEach((panel) => {
        panel.classList.toggle("active", panel.id === `tab-${target}`);
      });
    });
  });
}

/* ---------------- WhatsApp Bot ---------------- */
function appendChatMessage(role, text, meta = "") {
  const feed = $("chatFeed");
  const el = document.createElement("div");
  el.className = role === "user" ? "msg msg-user" : "msg msg-bot";
  if (meta) {
    const metaEl = document.createElement("span");
    metaEl.className = "msg-meta";
    metaEl.textContent = meta;
    el.appendChild(metaEl);
  }
  el.appendChild(document.createTextNode(text));
  feed.appendChild(el);
  feed.scrollTop = feed.scrollHeight;
}

async function sendWhatsAppMessage(rawText) {
  const message = rawText.trim();
  if (!message) return;
  appendChatMessage("user", message);
  $("chatInput").value = "";
  try {
    const res = await api("/api/whatsapp", {
      method: "POST",
      body: JSON.stringify({ message }),
    });
    const labelMap = {
      flow_1_cheapest_any_brand: "Flow 1 · Cheapest Any Brand",
      flow_2_brand_specific: "Flow 2 · Brand Specific",
      flow_3_switch_and_save: "Flow 3 · Switch & Save",
    };
    appendChatMessage("bot", res.reply, labelMap[res.flow] || "TrolleyLogic");
  } catch (err) {
    showToast(err.message, true);
  }
}

function renderWaStats() {
  if (!appState) return;
  const openCount = appState.shopping_lists.filter((l) => l.status === "OPEN").length;
  $("waStats").innerHTML = `
    <div class="stat-box">
      <div class="stat-value">${appState.catalogue.length}</div>
      <div class="stat-label">Tracked products</div>
    </div>
    <div class="stat-box">
      <div class="stat-value">${appState.combos.length}</div>
      <div class="stat-label">Active combos</div>
    </div>
    <div class="stat-box">
      <div class="stat-value">${openCount}</div>
      <div class="stat-label">Open lists</div>
    </div>
    <div class="stat-box">
      <div class="stat-value">${fmtRand(appState.discount_summary.total_saved)}</div>
      <div class="stat-label">Receipt savings</div>
    </div>
  `;
}

/* ---------------- Basket Optimiser ---------------- */
function renderProductSelect() {
  const select = $("addProductSelect");
  select.innerHTML = appState.catalogue
    .map(
      (p) =>
        `<option value="${escapeHtml(p.id)}">${escapeHtml(p.name)} (${fmtRand(p.effective_price)} best)</option>`
    )
    .join("");
}

function renderBasket() {
  const container = $("basketItems");
  if (!basket.length) {
    container.innerHTML = `<div class="empty-state">Add items above to compare stores.</div>`;
    return;
  }
  const byId = Object.fromEntries(appState.catalogue.map((p) => [p.id, p]));
  container.innerHTML = basket
    .map((entry, idx) => {
      const prod = byId[entry.product_id];
      if (!prod) return "";
      return `
        <div class="basket-item">
          <div>
            <div class="basket-name">${escapeHtml(prod.name)}</div>
            <div class="muted small">Best: ${fmtRand(prod.effective_price)} at ${escapeHtml(prod.cheapest_store || "—")}</div>
          </div>
          <div class="qty-controls">
            <button class="qty-btn" type="button" data-action="dec" data-idx="${idx}" aria-label="Decrease quantity">−</button>
            <span>${entry.quantity}</span>
            <button class="qty-btn" type="button" data-action="inc" data-idx="${idx}" aria-label="Increase quantity">+</button>
            <button class="qty-btn" type="button" data-action="rm" data-idx="${idx}" aria-label="Remove item">×</button>
          </div>
        </div>
      `;
    })
    .join("");

  container.querySelectorAll(".qty-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const idx = Number(btn.dataset.idx);
      const action = btn.dataset.action;
      if (action === "inc") basket[idx].quantity += 1;
      if (action === "dec") basket[idx].quantity = Math.max(1, basket[idx].quantity - 1);
      if (action === "rm") basket.splice(idx, 1);
      renderBasket();
      runOptimizer();
    });
  });
}

async function runOptimizer() {
  const hero = $("optimizerHero");
  const grid = $("storeComparisonGrid");
  const sublistsEl = $("sublistsContainer");
  if (!basket.length) {
    hero.innerHTML = `<div><strong>Your basket is empty.</strong><p class="muted">Add one or more products to see store totals.</p></div>`;
    grid.innerHTML = "";
    sublistsEl.innerHTML = "";
    return;
  }

  const maxStoresVal = $("maxStoresSelect").value;
  try {
    const res = await api("/api/optimize", {
      method: "POST",
      body: JSON.stringify({
        items: basket,
        max_stores: maxStoresVal === "all" ? null : Number(maxStoresVal),
      }),
    });
    const opt = res.optimization;
    const isSplit = opt.recommended_strategy === "split_store";
    hero.innerHTML = `
      <div>
        <span class="badge ${isSplit ? "badge-forest" : "badge-slate"}">${isSplit ? "Split-store saves most" : "Single-store plan"}</span>
        <div style="margin-top:6px; font-weight:700;">
          ${isSplit ? `Split across ${opt.stores_used.length} stores` : `Shop at ${escapeHtml(opt.cheapest_single_store || "one store")}`}
        </div>
        <div class="muted small">
          ${opt.savings_vs_single_store > 0
            ? `Saves ${fmtRand(opt.savings_vs_single_store)} vs cheapest single store (${escapeHtml(opt.cheapest_single_store)} at ${fmtRand(opt.cheapest_single_total)})`
            : "Lowest available total for your current store limit."}
        </div>
      </div>
      <div class="hero-amount">${fmtRand(opt.split_total)}</div>
    `;

    const stores = Object.values(opt.comparison.stores || {});
    grid.innerHTML = stores
      .map((s) => {
        const isCheapest = s.store === opt.cheapest_single_store;
        return `
          <div class="mini-card ${isCheapest ? "winner" : ""}">
            <div class="mini-card-head">
              <strong>${escapeHtml(s.store)}</strong>
              ${isCheapest ? `<span class="badge badge-forest">Cheapest 1-store</span>` : ""}
            </div>
            <div class="mini-price">${fmtRand(s.total)}</div>
            <div class="muted small">${s.matched_count} item(s)${s.missing_items.length ? ` · ${s.missing_items.length} missing` : " · Complete"}</div>
          </div>
        `;
      })
      .join("");

    const sublists = Object.values(opt.sublists || {});
    sublistsEl.innerHTML = sublists
      .map(
        (sl) => `
        <div class="mini-card">
          <div class="mini-card-head">
            <strong>${escapeHtml(sl.store)}</strong>
            <span class="badge badge-amber">${fmtRand(sl.subtotal)}</span>
          </div>
          <ul class="sublist-ul">
            ${sl.items
              .map(
                (i) =>
                  `<li><span>${i.quantity}× ${escapeHtml(i.name)}</span><span>${fmtRand(i.line_total)}</span></li>`
              )
              .join("")}
          </ul>
        </div>
      `
      )
      .join("");
  } catch (err) {
    showToast(err.message, true);
  }
}

/* ---------------- Receipt AI ---------------- */
function renderReceiptControls() {
  const sampleRow = $("sampleReceiptsRow");
  sampleRow.innerHTML = (appState.sample_receipts || [])
    .map(
      (s) =>
        `<button class="chip" type="button" data-sample-id="${escapeHtml(s.id)}">${escapeHtml(s.label)}</button>`
    )
    .join("");
  sampleRow.querySelectorAll(".chip").forEach((btn) => {
    btn.addEventListener("click", () => {
      const sample = appState.sample_receipts.find((s) => s.id === btn.dataset.sampleId);
      if (sample) $("receiptTextInput").value = sample.raw_text;
    });
  });

  if (!$("receiptTextInput").value && appState.sample_receipts.length) {
    const pnp = appState.sample_receipts.find((s) => s.id.includes("pnp")) || appState.sample_receipts[0];
    $("receiptTextInput").value = pnp.raw_text;
  }

  const select = $("attachListSelect");
  const prev = select.value;
  const openLists = appState.shopping_lists.filter((l) => l.status === "OPEN");
  select.innerHTML =
    openLists
      .map((l) => `<option value="${escapeHtml(l.id)}">${escapeHtml(l.name)} (OPEN)</option>`)
      .join("") + `<option value="">None (update product DB &amp; open lists only)</option>`;
  if (prev && [...select.options].some((o) => o.value === prev)) select.value = prev;
}

async function processReceipt() {
  const rawText = $("receiptTextInput").value;
  const attachedListId = $("attachListSelect").value || null;
  try {
    const res = await api("/api/receipt", {
      method: "POST",
      body: JSON.stringify({ raw_text: rawText, attached_list_id: attachedListId }),
    });
    appState = { ...appState, ...res.state };
    renderAll();
    renderReceiptResults(res);
    showToast(`Receipt processed from ${res.analysis.store || "store"} — prices updated.`);
  } catch (err) {
    showToast(err.message, true);
  }
}

function renderReceiptResults(res) {
  const { analysis, audit, whatsapp_reply } = res;
  const matchBadge =
    analysis.total_matches === true
      ? `<span class="badge badge-forest">Matches printed total ✓</span>`
      : analysis.total_matches === false
        ? `<span class="badge badge-amber">Diff ${fmtRand(analysis.discrepancy)}</span>`
        : `<span class="badge badge-slate">No printed total</span>`;

  const itemsHtml = analysis.items
    .map(
      (i) => `
      <tr>
        <td>
          <strong>${escapeHtml(i.raw_name)}</strong>
          <div class="muted small">${i.match_status === "matched" ? `Matched: ${escapeHtml(i.matched_product.name)}` : "Added as new product"}</div>
        </td>
        <td class="num">${i.quantity}</td>
        <td class="num">${fmtRand(i.price)}</td>
      </tr>
    `
    )
    .join("");

  $("receiptResults").innerHTML = `
    <div class="mini-card">
      <div class="mini-card-head">
        <strong>${escapeHtml(analysis.store || "Unknown store")} · ${escapeHtml(analysis.date || "Undated")}</strong>
        ${matchBadge}
      </div>
      <div class="muted small">Gross ${fmtRand(analysis.gross_total)} · Discounts ${fmtRand(analysis.discount_summary.total_saved)} · Net <strong>${fmtRand(analysis.net_total)}</strong></div>
    </div>

    <div>
      <h3>WhatsApp Flow 4 Reply</h3>
      <div class="wa-preview">${escapeHtml(whatsapp_reply)}</div>
    </div>

    <div>
      <h3>Receipt Update Rule Audit</h3>
      <div class="audit-grid">
        <div class="audit-pill"><strong>Attached list</strong>${audit.attached_updated ? escapeHtml(audit.attached_list_id) : "None attached"}</div>
        <div class="audit-pill"><strong>Other OPEN lists updated</strong>${audit.updated_open_list_ids.length ? escapeHtml(audit.updated_open_list_ids.join(", ")) : "None"}</div>
        <div class="audit-pill"><strong>CLOSED lists protected</strong>${audit.skipped_closed_list_ids.length ? escapeHtml(audit.skipped_closed_list_ids.join(", ")) : "None"}</div>
        <div class="audit-pill"><strong>DB updates / new items</strong>${audit.updated_product_ids.length} updated · ${audit.created_product_ids.length} created</div>
      </div>
    </div>

    <div class="table-wrap">
      <table class="data-table">
        <thead><tr><th>Line item</th><th class="num">Qty</th><th class="num">Total</th></tr></thead>
        <tbody>${itemsHtml}</tbody>
      </table>
    </div>
  `;
}

/* ---------------- Prices & Lists ---------------- */
function renderLists() {
  const container = $("listsGrid");
  container.innerHTML = appState.shopping_lists
    .map((sl) => {
      const isClosed = sl.status === "CLOSED";
      const totalDisplay =
        sl.totals && sl.totals.actual_total !== null && sl.totals.actual_total !== undefined
          ? `Actual ${fmtRand(sl.totals.actual_total)}`
          : `Est. ${fmtRand(sl.totals ? sl.totals.estimated_total : 0)}`;
      return `
        <div class="mini-card ${isClosed ? "" : "winner"}">
          <div class="mini-card-head">
            <strong>${escapeHtml(sl.name || sl.id)}</strong>
            <span class="badge ${isClosed ? "badge-slate" : "badge-forest"}">${escapeHtml(sl.status)}</span>
          </div>
          <div class="mini-price">${totalDisplay}</div>
          <div class="muted small">${sl.items.length} item(s)${sl.totals && sl.totals.savings > 0 ? ` · Saved ${fmtRand(sl.totals.savings)}` : ""}</div>
          <div class="list-actions">
            <button class="btn btn-subtle btn-sm" type="button" data-action="dup" data-id="${escapeHtml(sl.id)}">Duplicate w/ latest</button>
            ${isClosed ? "" : `<button class="btn btn-ghost btn-sm" type="button" data-action="close" data-id="${escapeHtml(sl.id)}">Close list</button>`}
          </div>
        </div>
      `;
    })
    .join("");

  container.querySelectorAll("button[data-action]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const id = btn.dataset.id;
      const endpoint = btn.dataset.action === "close" ? "/api/lists/close" : "/api/lists/duplicate";
      try {
        const res = await api(endpoint, { method: "POST", body: JSON.stringify({ list_id: id }) });
        appState.shopping_lists = res.shopping_lists;
        renderLists();
        renderReceiptControls();
        renderWaStats();
        showToast(btn.dataset.action === "close" ? "List locked as CLOSED." : "Duplicated list with latest prices.");
      } catch (err) {
        showToast(err.message, true);
      }
    });
  });
}

function renderStoreCell(product, storeName) {
  const sp = (product.store_prices || {})[storeName];
  if (!sp) return `<span class="muted">—</span>`;
  const price = typeof sp === "object" ? sp.price : sp;
  const promo = typeof sp === "object" ? sp.promo_price : null;
  const eff = promo && promo < price ? promo : price;
  const cls = promo && promo < price ? "price-promo" : eff === product.effective_price ? "price-best" : "";
  const tag = promo && promo < price ? ` <span class="badge badge-amber">Promo</span>` : "";
  return `<span class="${cls}">${fmtRand(eff)}</span>${tag}`;
}

function renderCatalogue() {
  const receiptCount = appState.catalogue.filter((p) => p.source === "receipt").length;
  $("catalogMetrics").innerHTML = `
    <span class="badge badge-slate">${appState.catalogue.length} products</span>
    <span class="badge badge-forest">${receiptCount} receipt-verified</span>
  `;

  $("catalogueBody").innerHTML = appState.catalogue
    .map(
      (p) => `
      <tr>
        <td><strong>${escapeHtml(p.name)}</strong></td>
        <td>${escapeHtml(p.size || "—")}</td>
        <td class="num">${renderStoreCell(p, "Shoprite")}</td>
        <td class="num">${renderStoreCell(p, "Checkers")}</td>
        <td class="num">${renderStoreCell(p, "Pick n Pay")}</td>
        <td class="num">${p.unit_price ? `${fmtRand(p.unit_price)}/${escapeHtml(p.unit_label.split("/")[1])}` : "—"}</td>
        <td><span class="badge ${p.source === "receipt" ? "badge-forest" : "badge-slate"}">${escapeHtml(p.source || "scraper")}</span></td>
      </tr>
    `
    )
    .join("");
}

function renderAll() {
  renderWaStats();
  renderProductSelect();
  renderBasket();
  runOptimizer();
  renderReceiptControls();
  renderLists();
  renderCatalogue();
}

/* ---------------- Bootstrap ---------------- */
async function init() {
  initTabs();

  appendChatMessage(
    "bot",
    "Sawubona! Ask me for the cheapest item ('10kg rice'), a brand check ('Tastic 10kg rice'), or paste your shopping list for switch-and-save suggestions.",
    "TrolleyLogic Ready"
  );

  $("chatForm").addEventListener("submit", (e) => {
    e.preventDefault();
    sendWhatsAppMessage($("chatInput").value);
  });

  $("chatInput").addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendWhatsAppMessage($("chatInput").value);
    }
  });

  $("clearChatBtn").addEventListener("click", () => {
    $("chatFeed").innerHTML = "";
    appendChatMessage("bot", "Chat cleared. Send a query or pick a chip above.", "TrolleyLogic");
  });

  document.querySelectorAll(".prompt-chips .chip").forEach((chip) => {
    chip.addEventListener("click", () => sendWhatsAppMessage(chip.dataset.prompt));
  });

  $("addToBasketBtn").addEventListener("click", () => {
    const pid = $("addProductSelect").value;
    const existing = basket.find((b) => b.product_id === pid);
    if (existing) existing.quantity += 1;
    else basket.push({ product_id: pid, quantity: 1 });
    renderBasket();
    runOptimizer();
  });

  $("maxStoresSelect").addEventListener("change", runOptimizer);

  $("receiptFileInput").addEventListener("change", (e) => {
    const file = e.target.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      $("receiptTextInput").value = String(reader.result || "");
      showToast(`Loaded ${file.name}`);
    };
    reader.readAsText(file);
  });

  $("processReceiptBtn").addEventListener("click", processReceipt);

  $("resetBtn").addEventListener("click", async () => {
    try {
      appState = await api("/api/reset", { method: "POST" });
      $("receiptResults").innerHTML = `<div class="empty-state"><p><strong>Demo state reset.</strong></p><p class="muted">Catalogue, lists, and receipt history restored to seed data.</p></div>`;
      renderAll();
      showToast("Demo reset to initial South African seed data.");
    } catch (err) {
      showToast(err.message, true);
    }
  });

  try {
    appState = await api("/api/state");
    renderAll();
  } catch (err) {
    showToast(`Could not load initial state: ${err.message}`, true);
  }
}

document.addEventListener("DOMContentLoaded", init);
