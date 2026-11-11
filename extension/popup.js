// Toolbar popup: your record, decisions waiting for an outcome, the on/off switch and a log download.
"use strict";

(function (root) {
  const JG = root.JG;
  const doc = root.document;
  const MAX_OPEN_SHOWN = 20;
  const OUTCOMES = [["me", "I was right"], ["ai", "AI was right"], ["both", "Both"], ["neither", "Neither"]];

  const fmt = (v) => (v === null ? "–" : `${v}%`);

  function el(tag, attrs, ...children) {
    const node = doc.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (k === "text") node.textContent = v;
      else node.setAttribute(k, v);
    }
    node.append(...children);
    return node;
  }

  function tile(label, value) {
    return el("div", { class: "tile" }, el("div", { class: "l", text: label }), el("div", { class: "v", text: value }));
  }

  function renderStats(s) {
    doc.getElementById("tiles").replaceChildren(
      tile("AI agreed with you", fmt(s.agreed_with_ai_pct)),
      tile("You switched, when it disagreed" + (s.partway_after_disagreeing_pct
        ? `, and moved partway ${fmt(s.partway_after_disagreeing_pct)}` : ""), fmt(s.switched_after_disagreeing_pct)),
      tile("You were right, when it disagreed", fmt(s.you_right_when_disagreeing_pct)),
      tile("Decisions", String(s.decisions)));
    const bands = s.calibration.filter((b) => b.n);
    const calibration = doc.getElementById("calibration");
    if (!bands.length) {
      calibration.replaceChildren(el("p", { class: "muted", text: "Pick how sure you are when you write a view, then record outcomes here. This shows whether your confidence matches how often you are right." }));
      return;
    }
    calibration.replaceChildren(...bands.map((b) => {
      const fill = el("span");
      fill.style.width = `${b.right_pct || 0}%`;
      return el("div", { class: "band" }, el("span", { text: `${b.band} sure` }), el("span", { class: "bar" }, fill),
        el("span", { text: `${fmt(b.right_pct)} of ${b.n}` }));
    }), el("p", { class: "muted note", text: calibrationNote(s, bands) }));
  }

  function calibrationNote(s, bands) {
    const score = s.brier === null ? "" : `Calibration score ${s.brier.toFixed(2)} from ${s.brier_n} decisions, where 0 is perfect and 0.25 is what always saying 50% scores. `;
    const few = bands.some((b) => !b.enough) ? "Bands with only a few decisions say little yet, since a good decision can still turn out badly." : "";
    return score + few;
  }

  function renderOpen(events, refresh) {
    const open = JG.records(events).filter((r) => !("winner" in r)).sort((a, b) => b.created - a.created);
    const list = doc.getElementById("open");
    if (!open.length) {
      list.replaceChildren(el("li", {}, el("p", { class: "muted", text: "Nothing waiting. Decisions you make with the gate appear here until you record how they turned out." })));
      return;
    }
    list.replaceChildren(...open.slice(0, MAX_OPEN_SHOWN).map((r) => {
      const when = new Date(r.created * 1000).toLocaleDateString(undefined, { day: "numeric", month: "short" });
      const buttons = OUTCOMES.map(([winner, label]) => {
        const b = el("button", { type: "button", class: "jg-secondary", text: label });
        b.addEventListener("click", () => JG.append(JG.resolveEvent(r.id, winner)).then(refresh, showError));
        return b;
      });
      return el("li", {}, el("div", { class: "when", text: when }), el("div", { text: r.take }),
        el("div", { class: "jg-actions" }, ...buttons));
    }));
  }

  function showError(e) {
    console.error("Judgement Gate:", e);
    doc.getElementById("open").prepend(el("li", { class: "jg-error", text: "Could not save that. Please try again." }));
  }

  async function refresh() {
    const events = await JG.loadEvents();
    renderStats(JG.stats(events));
    renderOpen(events, refresh);
  }

  async function exportLog(event) {
    event.preventDefault();
    const blob = new root.Blob([JG.toJsonl(await JG.loadEvents())], { type: "application/x-ndjson" });
    const link = el("a", { href: root.URL.createObjectURL(blob), download: "judgement-gate-log.jsonl" });
    link.click();
    root.URL.revokeObjectURL(link.href);
  }

  async function init() {
    const toggle = doc.getElementById("enabled");
    toggle.checked = await JG.isEnabled();
    toggle.addEventListener("change", () => JG.setEnabled(toggle.checked).catch(showError));
    doc.getElementById("export").addEventListener("click", (e) => exportLog(e).catch(showError));
    await refresh();
  }

  init().catch(showError);
})(globalThis);
