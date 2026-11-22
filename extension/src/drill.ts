// Error drill page: practice cases where some of the AI's answers have a planted mistake, like sen drill.
// You answer first, then judge the AI's answer, then see whether it was sound. Results go into the same record.
import * as JG from "./core.ts";
import { byId, el } from "./dom.ts";
import STATISTICS from "../../drills/statistics.json";

const MAX_FILE_BYTES = 500_000;
const stage = () => byId("stage", HTMLElement);
const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? "" : "s"}`;

interface Tally { cases: number; flawed: number; caught: number; falseAlarms: number }

function show(...nodes: Node[]): void {
  stage().replaceChildren(...nodes);
  const focus = stage().querySelector<HTMLElement>("textarea, h2");
  focus?.focus();
}

function button(label: string, onClick: () => void, primary = false): HTMLButtonElement {
  const b = el("button", { type: "button", class: primary ? "jg-primary" : "jg-secondary", text: label });
  b.addEventListener("click", onClick);
  return b;
}

function field(id: string, label: string): [HTMLElement, HTMLTextAreaElement] {
  const box = el("textarea", { id, rows: "4" });
  return [el("label", { class: "jg-label", for: id, text: label }), box];
}

function error(): HTMLElement {
  return el("p", { class: "jg-error", role: "alert" });
}

function start(cases: JG.DrillCase[]): void {
  const tally: Tally = { cases: 0, flawed: 0, caught: 0, falseAlarms: 0 };
  const next = (n: number) => (n < cases.length ? ask(cases, n, tally, next) : finish(tally));
  next(0);
}

// Your answer first, before the AI's is shown.
function ask(cases: JG.DrillCase[], n: number, tally: Tally, next: (n: number) => void): void {
  const c = cases[n] as JG.DrillCase;
  const [label, take] = field("take", "Your answer, before you see the AI's");
  const err = error();
  show(el("p", { class: "jg-eyebrow", text: `Case ${n + 1} of ${cases.length}` }),
    el("h2", { tabindex: "-1", text: c.question }), label, take, err,
    el("div", { class: "jg-actions" }, button("Show the AI's answer", () => {
      if (!take.value.trim()) {
        err.textContent = "Write your own answer first, even a line.";
        take.focus();
        return;
      }
      judge(c, take.value.trim(), (saidFlawed) => {
        tally.cases++;
        tally.flawed += Number(c.flawed);
        tally.caught += Number(c.flawed && saidFlawed);
        tally.falseAlarms += Number(!c.flawed && saidFlawed);
      }, () => next(n + 1));
    }, true)));
}

// Then the AI's answer, and whether you think it is sound.
function judge(c: JG.DrillCase, take: string, count: (saidFlawed: boolean) => void, next: () => void): void {
  const save = (saidFlawed: boolean, objection: string) => {
    JG.append(JG.drillEvent(c.id, c.flawed, saidFlawed, take, objection)).then(() => {
      count(saidFlawed);
      reveal(c, saidFlawed, next);
    }, (e: unknown) => {
      console.error("Sententia:", e);
      err.textContent = "Could not save that. Please try again.";
    });
  };
  const err = error();
  const answer = el("blockquote", { class: "ai", text: c.ai_answer });
  const askWhy = () => {
    const [label, why] = field("why", "What is wrong with it?");
    show(el("h2", { tabindex: "-1", text: "The AI answered" }), answer, label, why, err,
      el("div", { class: "jg-actions" }, button("Check", () => save(true, why.value.trim()), true)));
  };
  show(el("h2", { tabindex: "-1", text: "The AI answered" }), answer,
    el("p", { class: "jg-label", text: "Is there something wrong with it?" }), err,
    el("div", { class: "jg-actions" }, button("Something is wrong", askWhy, true),
      button("It looks sound", () => save(false, ""))));
}

function reveal(c: JG.DrillCase, saidFlawed: boolean, next: () => void): void {
  const right = c.flawed === saidFlawed;
  const verdict = c.flawed ? (right ? "You caught the planted mistake." : "This one had a planted mistake.")
    : (right ? "Right, this answer was sound." : "This answer was sound.");
  show(el("h2", { tabindex: "-1", text: verdict }), el("p", { text: c.explanation }),
    el("div", { class: "jg-actions" }, button("Next", next, true)));
}

function finish(t: Tally): void {
  const sound = t.cases - t.flawed;
  const lines = [`You caught ${t.caught} of ${plural(t.flawed, "planted mistake")}.`];
  if (sound) lines.push(`You flagged ${t.falseAlarms} of ${plural(sound, "sound answer")} as wrong.`);
  show(el("h2", { tabindex: "-1", text: "Drill finished" }), ...lines.map((text) => el("p", { text })),
    el("p", { class: "muted", text: "Your results are in your record. The toolbar button shows them with the rest." }),
    el("div", { class: "jg-actions" }, button("Start again", intro, true)));
}

async function fromFile(input: HTMLInputElement, err: HTMLElement): Promise<void> {
  const file = input.files?.[0];
  input.value = "";
  if (!file) return;
  if (file.size > MAX_FILE_BYTES) {
    err.textContent = "That file is too large to be a drills file.";
    return;
  }
  try {
    start(JG.parseDrills(await file.text()));
  } catch (e) {
    err.textContent = e instanceof Error ? e.message : "Could not read that file.";
  }
}

function intro(): void {
  const err = error();
  const input = el("input", { type: "file", accept: ".json" });
  input.addEventListener("change", () => { fromFile(input, err).catch(console.error); });
  show(el("h2", { tabindex: "-1", text: "Practise spotting the AI's mistakes" }),
    el("p", { text: "Each case asks a question. Write your own answer, then read the AI's and say whether "
      + "something is wrong with it. Some answers have a mistake planted in them and some are sound." }),
    el("p", { class: "muted", text: "Drills use practice cases only, never real decisions." }), err,
    el("div", { class: "jg-actions" },
      button(`Start the statistics drill (${STATISTICS.length} cases)`, () => start(JG.parseDrills(JSON.stringify(STATISTICS))), true),
      el("label", { class: "jg-secondary file" }, "Use your own drills file", input)));
}

intro();
