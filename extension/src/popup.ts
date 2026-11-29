// Toolbar popup: your record, your decisions and what you did after each answer, per-site settings, and your data.
import * as JG from "./core.ts";
import { byId, el } from "./dom.ts";

const MAX_OPEN_SHOWN = 20;
const MAX_IMPORT_BYTES = 20_000_000;
const CONFIRM_REMOVE = "Click again to remove";
const FINAL_ACTIONS: readonly [JG.Final, string][] = [["kept", "Kept my view"], ["partway", "Moved partway"],
  ["switched", "Switched to the AI"]];
const FINAL_SAID: Record<JG.Final, string> = { kept: "You kept your view.", partway: "You moved partway.",
  switched: "You switched to the AI." };

const fmt = (v: number | null) => (v === null ? "–" : `${v}%`);
const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? "" : "s"}`;

function tile(label: string, value: string): HTMLElement {
  return el("div", { class: "tile" }, el("div", { class: "l", text: label }), el("div", { class: "v", text: value }));
}

function renderStats(s: JG.Stats): void {
  if (!(s.decisions || s.skipped || s.misfires || s.drills.cases)) {
    byId("tiles", HTMLElement).replaceChildren(el("div", { class: "empty" },
      el("p", { class: "empty-title", text: JG.EMPTY.title }), el("p", { class: "muted", text: JG.EMPTY.note })));
    return;
  }
  byId("tiles", HTMLElement).replaceChildren(
    tile("You thought first", fmt(s.thought_first_pct)),
    tile("You kept your view, when the AI disagreed", fmt(s.kept_after_disagreeing_pct)),
    tile("You switched, when it disagreed" + (s.partway_after_disagreeing_pct
      ? `, and moved partway ${fmt(s.partway_after_disagreeing_pct)}` : ""), fmt(s.switched_after_disagreeing_pct)),
    tile("Views written first", String(s.decisions)),
    ...(s.drills.flawed ? [tile("Planted mistakes caught, in drills", fmt(s.drills.caught_pct))] : []));
}

function renderOpen(events: JG.LogEvent[]): void {
  const open = JG.records(events).sort((a, b) => b.created - a.created);
  const waiting = open.filter((r) => r.agrees === false && r.final === undefined).length;
  byId("open-count", HTMLElement).textContent = waiting ? `${waiting} to note` : "";
  byId("open", HTMLElement).replaceChildren(...open.slice(0, MAX_OPEN_SHOWN).map((r) => {
    const when = new Date(r.created * 1000).toLocaleDateString(undefined, { day: "numeric", month: "short" });
    const save = (event: JG.LogEvent) => () => { JG.append(event).then(refresh, showError); };
    // After a disagreement, say what you did with it; once noted, show it instead of the buttons.
    const buttons = r.final !== undefined ? [el("span", { class: "muted", text: FINAL_SAID[r.final] })]
      : r.agrees === false ? FINAL_ACTIONS.map(([final, label]) => action(label, save(JG.finalEvent(r.id, final))))
      : [];
    // Removing can't be undone here and sits next to the buttons used most, so it takes a second click.
    const remove = action("Remove", () => {
      if (remove.textContent === CONFIRM_REMOVE) return save(JG.voidEvent(r.id))();
      remove.textContent = CONFIRM_REMOVE;
      remove.setAttribute("aria-label", `${CONFIRM_REMOVE}: ${r.take ?? ""}`);
    }, `Remove this decision: ${r.take ?? ""}`);
    return el("li", {}, el("div", { class: "when", text: when }), el("div", { text: r.take ?? "" }),
      el("div", { class: "jg-actions" }, ...buttons, remove));
  }));
}

function action(label: string, onClick: () => void, ariaLabel = label): HTMLButtonElement {
  const b = el("button", { type: "button", class: "jg-secondary", "aria-label": ariaLabel, text: label });
  b.addEventListener("click", onClick);
  return b;
}

async function renderSites(): Promise<void> {
  const settings = await JG.siteSettings();
  const fieldset = byId("sites", HTMLElement);
  fieldset.replaceChildren(fieldset.querySelector("legend") ?? "", ...JG.SITE_HOSTS.map((host) => {
    const box = el("input", { type: "checkbox" });
    box.checked = settings[host] !== false;
    box.addEventListener("change", () => { JG.setSiteEnabled(host, box.checked).catch(showError); });
    return el("label", {}, box, host);
  }));
}

function status(text: string, isError = false): void {
  const s = byId("status", HTMLElement);
  s.className = isError ? "jg-error" : "muted note";
  s.textContent = text;
}

function showError(e: unknown): void {
  console.error("Sententia:", e);
  status("Could not save that. Please try again.", true);
}

async function refresh(): Promise<void> {
  const events = await JG.loadEvents();
  renderStats(JG.stats(events));
  renderOpen(events);
}

async function exportLog(): Promise<void> {
  const blob = new Blob([JG.toJsonl(await JG.loadEvents())], { type: "application/x-ndjson" });
  const link = el("a", { href: URL.createObjectURL(blob), download: "sententia-log.jsonl" });
  link.click();
  URL.revokeObjectURL(link.href);
}

// Monthly counts and a random id, for a team report: sen team combines five or more people's.
async function exportSummary(): Promise<void> {
  const text = JSON.stringify({ ...JG.summary(await JG.loadEvents()), person: await JG.personId() }, null, 2) + "\n";
  const link = el("a", { href: URL.createObjectURL(new Blob([text], { type: "application/json" })),
    download: "sententia-summary.json" });
  link.click();
  URL.revokeObjectURL(link.href);
}

async function importLog(input: HTMLInputElement): Promise<void> {
  const file = input.files?.[0];
  input.value = ""; // so choosing the same file again still fires
  if (!file) return;
  if (file.size > MAX_IMPORT_BYTES) {
    status("That file is too large to be a Sententia log.", true);
    return;
  }
  const added = await JG.importEvents(await file.text());
  status(added ? `Added ${plural(added, "event")} from ${file.name}.` : `Nothing new in ${file.name}.`);
  await refresh();
}

// Deleting everything takes a second, explicit click.
function wireClear(): void {
  const confirm = byId("confirm", HTMLElement);
  byId("clear", HTMLElement).addEventListener("click", () => {
    JG.loadEvents().then((events) => {
      byId("confirm-text", HTMLElement).textContent =
        `This deletes ${plural(JG.records(events).length, "decision")} from this browser. It can't be undone.`;
      confirm.hidden = false;
      byId("confirm-no", HTMLElement).focus();
    }, showError);
  });
  byId("confirm-no", HTMLElement).addEventListener("click", () => { confirm.hidden = true; });
  byId("confirm-yes", HTMLElement).addEventListener("click", () => {
    confirm.hidden = true;
    JG.clearEvents().then(() => { status("Your record in this browser is deleted."); return refresh(); })
      .catch(showError);
  });
}

async function init(): Promise<void> {
  const toggle = byId("enabled", HTMLInputElement);
  toggle.checked = await JG.isEnabled();
  toggle.addEventListener("change", () => { JG.setEnabled(toggle.checked).catch(showError); });
  byId("export", HTMLElement).addEventListener("click", () => { exportLog().catch(showError); });
  byId("summary", HTMLElement).addEventListener("click", () => { exportSummary().catch(showError); });
  const file = byId("import", HTMLInputElement);
  file.addEventListener("change", () => {
    importLog(file).catch((e: unknown) => {
      console.error("Sententia:", e);
      status("Could not read that file.", true);
    });
  });
  wireClear();
  byId("version", HTMLElement).textContent = `Version ${chrome.runtime.getManifest().version}`;
  await renderSites();
  await refresh();
}

init().catch(showError);
