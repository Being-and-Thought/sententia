// Toolbar popup: your record, decisions waiting for an outcome, the on/off switch and a log download.
import * as JG from "./core.ts";
import { byId, el } from "./dom.ts";

const MAX_OPEN_SHOWN = 20;
const OUTCOMES: readonly [JG.Winner, string][] = [
  ["me", "I was right"], ["ai", "AI was right"], ["both", "Both"], ["neither", "Neither"]];

const fmt = (v: number | null) => (v === null ? "–" : `${v}%`);

function tile(label: string, value: string): HTMLElement {
  return el("div", { class: "tile" }, el("div", { class: "l", text: label }), el("div", { class: "v", text: value }));
}

function renderStats(s: JG.Stats): void {
  byId("tiles", HTMLElement).replaceChildren(
    tile("AI agreed with you", fmt(s.agreed_with_ai_pct)),
    tile("You switched, when it disagreed" + (s.partway_after_disagreeing_pct
      ? `, and moved partway ${fmt(s.partway_after_disagreeing_pct)}` : ""), fmt(s.switched_after_disagreeing_pct)),
    tile("You were right, when it disagreed", fmt(s.you_right_when_disagreeing_pct)),
    tile("Decisions", String(s.decisions)));
  const bands = s.calibration.filter((b) => b.n);
  const calibration = byId("calibration", HTMLElement);
  if (!bands.length) {
    calibration.replaceChildren(el("p", { class: "muted", text: "Pick how sure you are when you write a view, and record outcomes here, to see whether your confidence matches your results." }));
    return;
  }
  calibration.replaceChildren(...bands.map((b) => {
    const fill = el("span");
    fill.style.width = `${b.right_pct ?? 0}%`;
    return el("div", { class: "band" }, el("span", { text: `${b.band} sure` }), el("span", { class: "bar" }, fill),
      el("span", { text: `${fmt(b.right_pct)} of ${b.n}` }));
  }), el("p", { class: "muted note", text: calibrationNote(s, bands) }));
}

function calibrationNote(s: JG.Stats, bands: JG.Band[]): string {
  const score = s.brier === null ? "" : `Calibration score ${s.brier.toFixed(2)} from ${s.brier_n} decisions (0 is perfect, 0.25 is always guessing 50%). `;
  const few = bands.some((b) => !b.enough) ? "Bands with few decisions say little yet." : "";
  return score + few;
}

function renderOpen(events: JG.LogEvent[]): void {
  const open = JG.records(events).filter((r) => r.winner === undefined).sort((a, b) => b.created - a.created);
  const list = byId("open", HTMLElement);
  if (!open.length) {
    list.replaceChildren(el("li", {}, el("p", { class: "muted", text: "Nothing waiting. Decisions appear here until you record how they turned out." })));
    return;
  }
  list.replaceChildren(...open.slice(0, MAX_OPEN_SHOWN).map((r) => {
    const when = new Date(r.created * 1000).toLocaleDateString(undefined, { day: "numeric", month: "short" });
    const buttons = OUTCOMES.map(([winner, label]) => {
      const b = el("button", { type: "button", class: "jg-secondary", text: label });
      b.addEventListener("click", () => { JG.append(JG.resolveEvent(r.id, winner)).then(refresh, showError); });
      return b;
    });
    return el("li", {}, el("div", { class: "when", text: when }), el("div", { text: r.take ?? "" }),
      el("div", { class: "jg-actions" }, ...buttons));
  }));
}

function showError(e: unknown): void {
  console.error("Sententia:", e);
  byId("open", HTMLElement).prepend(el("li", { class: "jg-error", text: "Could not save that. Please try again." }));
}

async function refresh(): Promise<void> {
  const events = await JG.loadEvents();
  renderStats(JG.stats(events));
  renderOpen(events);
}

async function exportLog(event: Event): Promise<void> {
  event.preventDefault();
  const blob = new Blob([JG.toJsonl(await JG.loadEvents())], { type: "application/x-ndjson" });
  const link = el("a", { href: URL.createObjectURL(blob), download: "sententia-log.jsonl" });
  link.click();
  URL.revokeObjectURL(link.href);
}

async function init(): Promise<void> {
  const toggle = byId("enabled", HTMLInputElement);
  toggle.checked = await JG.isEnabled();
  toggle.addEventListener("change", () => { JG.setEnabled(toggle.checked).catch(showError); });
  byId("export", HTMLElement).addEventListener("click", (e) => { exportLog(e).catch(showError); });
  await refresh();
}

init().catch(showError);
