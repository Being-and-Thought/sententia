// Sententia content script: stops a judgement-call message from sending until you have written your own view.
// Your view is stored in this browser only and is never put into the chat, so the AI cannot just agree with it.
import * as JG from "./core.ts";
import { el } from "./dom.ts";

interface Site { composer: string; send: string }
interface Mounted { host: HTMLElement; shadow: ShadowRoot }

// shortcut: selectors for each site's composer and send button. Sites change their markup, so check these
// first when the gate stops appearing, and add a site here to support it.
const SITES: Record<JG.SiteHost, Site> = {
  "chatgpt.com": {
    composer: "#prompt-textarea",
    send: 'button[data-testid="send-button"], #composer-submit-button',
  },
  "claude.ai": {
    composer: 'div.ProseMirror[contenteditable="true"]',
    send: 'button[aria-label="Send message"], button[aria-label="Send Message"]',
  },
};
const FALLBACK: Site = { composer: '[contenteditable="true"], textarea', send: 'button[type="submit"]' };
const CONFIDENCE_CHOICES = [50, 60, 70, 80, 90, 100];
const MIN_ANCHOR_SPACE_PX = 360; // the card needs this much room above the message box to sit there
// After a view or a skip, follow-ups in the same chat aren't gated again for this long, matching the Python hook.
const FOLLOW_UP_WINDOW_MS = 30 * 60 * 1000;
const NEW_CHAT_PATHS = ["/", "/new"]; // ChatGPT and Claude's empty-chat pages: a new conversation is gated afresh
// Added to your message when you choose to learn first. Unlike your view, this is meant for the AI.
const LEARN_REQUEST = "\n\nBefore giving your view or a recommendation, explain the few ideas I need to judge this "
  + "well in under 200 words and name one or two reputable sources. Then ask me three short questions to check I "
  + "understand, and wait for my answers before telling me what you think.";
const LEARN_SEND_DELAY_MS = 100; // rich editors update their state after the insert, so the send waits briefly
// Added to your message when you ask for a critical read. Your expected objection is not sent.
const REVIEW_REQUEST = "\n\nBefore this goes out, read it as a critical reader who wants it to fail, not as a "
  + "collaborator helping me finish it. Don't polish the wording or praise it. List the strongest objections, most "
  + "serious first, including whether the evidence, statistics and sources support each claim as it is worded. For "
  + "each, say who would raise it and what would fix it, and say plainly if it isn't ready to go out.";
const WEAK_VIEW = "That isn't a view yet. Say what you'd do and why, even as a guess.";
const FIRM_VIEW = "Your record shows you often switch to the AI or skip this step, so for now please pick how sure you are.";

const host = location.hostname.replace(/^www\./, "");
const site = (JG.SITE_HOSTS as readonly string[]).includes(host) ? SITES[host as JG.SiteHost] : FALLBACK;
const state = { enabled: true, siteOn: true, bypass: false, gateOpen: false, answeredAt: 0, level: "normal" as JG.Level,
  lastViewMs: 0 };

const logError = (what: string) => (e: unknown) => console.error(`Sententia: could not ${what}`, e);

// How hard the gate presses depends on your record, so keep it current as events are saved.
async function loadRecord(): Promise<void> {
  const events = await JG.loadEvents();
  state.level = JG.gateLevel(JG.stats(events));
  state.lastViewMs = Math.max(0, ...JG.records(events).map((r) => r.created * 1000));
}

JG.isEnabled().then((on) => { state.enabled = on; }, logError("read the on/off switch"));
const loadSite = () => JG.siteSettings().then((s) => { state.siteOn = s[host] !== false; }, logError("read your settings"));
loadSite();
loadRecord().catch(logError("read your record"));
chrome.storage.onChanged.addListener((changes) => {
  if (JG.ENABLED_KEY in changes) state.enabled = changes[JG.ENABLED_KEY]?.newValue !== false;
  if (JG.EVENTS_KEY in changes) loadRecord().catch(logError("read your record"));
  if (JG.SITES_KEY in changes) loadSite();
});

const composerEl = () => document.querySelector<HTMLElement>(site.composer);
const textOf = (node: HTMLElement) =>
  (node instanceof HTMLTextAreaElement ? node.value : node.innerText || node.textContent || "");
const closest = (target: EventTarget | null, selector: string) =>
  (target instanceof Element ? target.closest<HTMLElement>(selector) : null);

function intercept(event: Event, text: string): void {
  if (state.bypass) return;
  if (state.gateOpen) {
    event.preventDefault();
    event.stopImmediatePropagation();
    return;
  }
  if (!state.enabled || !state.siteOn || (isFollowUp() && !text.includes(JG.REVIEW_MARKER))) return;
  const review = JG.isReviewRequest(text);
  if (!review && (!JG.isJudgementCall(text) || stepsBack())) return;
  event.preventDefault();
  event.stopImmediatePropagation();
  if (review) openReview();
  else openGate(text);
}

// With a long record of writing your view first and mostly standing by it, the gate asks at most once a day.
function stepsBack(): boolean {
  return state.level === "light" && Date.now() - state.lastViewMs < JG.lightGapMs();
}

function isFollowUp(): boolean {
  const newChat = NEW_CHAT_PATHS.includes(location.pathname.replace(/\/$/, "") || "/");
  return !newChat && Date.now() - state.answeredAt < FOLLOW_UP_WINDOW_MS;
}

function onKeydown(event: KeyboardEvent): void {
  if (event.key !== "Enter" || event.shiftKey || event.isComposing) return;
  const composer = closest(event.target, site.composer);
  if (composer) intercept(event, textOf(composer));
}

function onClick(event: MouseEvent): void {
  if (!closest(event.target, site.send)) return;
  const composer = composerEl();
  if (composer) intercept(event, textOf(composer));
}

// Sends the message the gate stopped, letting it past the gate this once.
function send(): void {
  state.answeredAt = Date.now();
  state.bypass = true;
  try {
    const button = document.querySelector<HTMLElement>(site.send);
    const composer = composerEl();
    if (button) button.click();
    else if (composer) composer.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true }));
  } finally {
    state.bypass = false;
  }
}

// Adds text to the end of the message box. Returns false if the site's editor didn't accept it.
function appendToComposer(text: string): boolean {
  const composer = composerEl();
  if (!composer) return false;
  if (composer instanceof HTMLTextAreaElement) {
    composer.value += text;
    composer.dispatchEvent(new Event("input", { bubbles: true }));
    return true;
  }
  composer.focus();
  const range = document.createRange();
  range.selectNodeContents(composer);
  range.collapse(false);
  const selection = getSelection();
  if (!selection) return false;
  selection.removeAllRanges();
  selection.addRange(range);
  // Rich editors such as ProseMirror only pick up text that comes through the browser's editing commands.
  return document.execCommand("insertText", false, text);
}

function mount(card: HTMLElement, className: string): Mounted {
  const host = el("div", { "data-sententia": "" });
  const shadow = host.attachShadow({ mode: "open" });
  shadow.append(el("link", { rel: "stylesheet", href: chrome.runtime.getURL("panel.css") }),
    el("div", { class: className }, card));
  document.body.append(host);
  return { host, shadow };
}

function confidencePicker(): { group: HTMLElement; value: () => number | null } {
  const group = el("div", { class: "jg-choices", role: "radiogroup", "aria-label": "How sure are you?" });
  let chosen: number | null = null;
  for (const value of CONFIDENCE_CHOICES) {
    const b = el("button", { type: "button", role: "radio", "aria-checked": "false", text: `${value}%` });
    b.addEventListener("click", () => {
      chosen = chosen === value ? null : value;
      for (const other of group.children) other.setAttribute("aria-checked", String(other === b && chosen !== null));
    });
    group.append(b);
  }
  return { group, value: () => chosen };
}

function button(label: string, primary: boolean, onClick: () => void): HTMLButtonElement {
  const b = el("button", { type: "button", class: primary ? "jg-primary" : "jg-secondary", text: label });
  b.addEventListener("click", onClick);
  return b;
}

const keyHint = (text: string) => el("p", { class: "jg-keys", text });

function submitOnEnter(field: HTMLTextAreaElement, onSubmit: () => void): void {
  field.addEventListener("keydown", (e) => {
    if (e.key !== "Enter" || e.shiftKey || e.isComposing) return;
    e.preventDefault();
    onSubmit();
  });
}

// Sits the card just above the site's message box, so it reads as part of the page. Centred if there's no room.
function anchorToComposer(mounted: Mounted): void {
  const rect = composerEl()?.getBoundingClientRect();
  const wrap = mounted.shadow.querySelector<HTMLElement>(".jg-backdrop");
  const card = wrap?.firstElementChild;
  if (!rect || rect.top < MIN_ANCHOR_SPACE_PX || !wrap || !(card instanceof HTMLElement)) return;
  wrap.classList.add("jg-anchored");
  wrap.style.paddingLeft = `${Math.max(16, rect.left)}px`;
  wrap.style.paddingBottom = `${innerHeight - rect.top + 12}px`;
  card.style.width = `${Math.min(rect.width, 560)}px`;
}

function dialog(title: string, ...children: HTMLElement[]): HTMLElement {
  return el("div", { class: "jg-card", role: "dialog", "aria-modal": "true", "aria-labelledby": "jg-title",
    "aria-describedby": "jg-sub" },
    el("p", { class: "jg-eyebrow", text: "Sententia" }), el("h2", { id: "jg-title", text: title }), ...children);
}

type OnSaveView = (take: string, confidence: number | null, error: HTMLElement) => void;

interface Exits { onSkip: () => void; onWrong: () => void }

const exitButtons = (exits: Exits) =>
  [button("Skip", false, exits.onSkip), button("Not a judgement call", false, exits.onWrong)];

function gateCard(onSave: OnSaveView, onLearn: (error: HTMLElement) => void, exits: Exits) {
  const take = el("textarea", { id: "jg-take", rows: "3", placeholder: "I would ... because ..." });
  const picker = confidencePicker();
  const error = el("p", { class: "jg-error", role: "alert" });
  const sure = state.level === "firm" ? "How sure are you?" : "How sure are you? (optional)";
  const save = () => onSave(take.value.trim(), picker.value(), error);
  const card = dialog("What would you do, and why?",
    el("p", { id: "jg-sub", class: "jg-sub", text: "Write down your own view before the AI answers. It stays in this browser and the AI never sees it." }),
    el("label", { for: "jg-take", class: "jg-label", text: "Your view" }), take,
    el("p", { class: "jg-label", text: sure }), picker.group,
    el("p", { class: "jg-sub jg-hint", text: "Not sure enough to judge? Learn the basics first has the AI explain and test you before giving a view." }),
    error, el("div", { class: "jg-actions" },
      button("Save my view and send", true, save),
      button("Learn the basics first", false, () => onLearn(error)), ...exitButtons(exits)),
    keyHint("Enter to save · Shift+Enter for a new line · Tab then 1–6 for how sure · Esc to go back"));
  submitOnEnter(take, save);
  card.addEventListener("keydown", (e) => {
    const n = Number(e.key);
    if (e.target === take || !Number.isInteger(n) || n < 1 || n > CONFIDENCE_CHOICES.length) return;
    const choice = picker.group.children[n - 1];
    if (choice instanceof HTMLElement) choice.click();
  });
  return { card, take };
}

function reviewCard(onSave: (attack: string, error: HTMLElement) => void, exits: Exits) {
  const attack = el("textarea", { id: "jg-take", rows: "3", placeholder: "A critic would say ... because ..." });
  const error = el("p", { class: "jg-error", role: "alert" });
  const save = () => onSave(attack.value.trim(), error);
  const card = dialog("What would a critical reader attack?",
    el("p", { id: "jg-sub", class: "jg-sub", text: "Before this goes out, write the strongest objection a critic could raise. It stays in this browser, and the AI then reads your work as a critic would." }),
    el("label", { for: "jg-take", class: "jg-label", text: "The objection you expect" }), attack,
    error, el("div", { class: "jg-actions" },
      button("Save and ask for a critical read", true, save), ...exitButtons(exits)),
    keyHint("Enter to save · Shift+Enter for a new line · Esc to go back"));
  submitOnEnter(attack, save);
  return { card, take: attack };
}

// Opens a card as a modal over the page, holding the message until the card is closed.
function openModal(card: HTMLElement, focus: HTMLElement): Mounted {
  state.gateOpen = true;
  const mounted = mount(card, "jg-backdrop");
  anchorToComposer(mounted);
  mounted.shadow.addEventListener("keydown", (e) => {
    if (!(e instanceof KeyboardEvent)) return;
    if (e.key === "Escape") closeModal(mounted);
    if (e.key === "Tab") keepFocusInside(e, card, mounted.shadow);
    e.stopPropagation(); // keep the site's own shortcuts out of the panel
  });
  focus.focus();
  return mounted;
}

// Tab and Shift+Tab cycle through the card's controls rather than escaping to the page behind it.
function keepFocusInside(e: KeyboardEvent, card: HTMLElement, shadow: ShadowRoot): void {
  const controls = [...card.querySelectorAll<HTMLElement>("button, textarea, input, a[href]")];
  const first = controls[0];
  const last = controls[controls.length - 1];
  if (!first || !last) return;
  const leaving = e.shiftKey ? shadow.activeElement === first : shadow.activeElement === last;
  if (!leaving) return;
  e.preventDefault();
  (e.shiftKey ? last : first).focus();
}

function closeModal(mounted: Mounted): void {
  state.gateOpen = false;
  mounted.host.remove();
  composerEl()?.focus(); // back to where you were typing
}

// Sends the message without a view, noting only whether it was skipped or wasn't a judgement call.
function sendWithout(event: JG.LogEvent, mounted: Mounted): void {
  JG.append(event).catch(logError("save"));
  closeModal(mounted);
  send();
}

const exitsFor = (h: ReturnType<typeof holder>): Exits => ({
  onSkip: () => sendWithout(JG.skipEvent(), h.mounted()),
  onWrong: () => sendWithout(JG.misfireEvent(), h.mounted()),
});

// Adds a request to the message and sends it after the editor has caught up. Returns false if the site refused it.
function addAndSend(text: string, mounted: Mounted): boolean {
  if (!appendToComposer(text)) return false;
  closeModal(mounted);
  setTimeout(send, LEARN_SEND_DELAY_MS);
  return true;
}

// The card's buttons need the mounted card, which exists only once the card is built, so they read it from here.
function holder(): { mounted: () => Mounted; set: (m: Mounted) => void } {
  let current: Mounted | null = null;
  return {
    mounted: () => {
      if (!current) throw new Error("Sententia: the card is not open");
      return current;
    },
    set: (m) => { current = m; },
  };
}

function openGate(prompt: string): void {
  const h = holder();
  const onSave: OnSaveView = (take, confidence, error) => {
    if (JG.isWeakTake(take)) {
      error.textContent = WEAK_VIEW;
      return;
    }
    if (state.level === "firm" && confidence === null) {
      error.textContent = FIRM_VIEW;
      return;
    }
    const event = JG.commitEvent(prompt, take, confidence);
    JG.append(event).catch(logError("save your view"));
    closeModal(h.mounted());
    openTracker(event.id, take);
    send();
  };
  const onLearn = (error: HTMLElement) => {
    if (addAndSend(LEARN_REQUEST, h.mounted())) return;
    error.textContent = "Couldn't add this to your message here. Ask the AI yourself to explain the basics and test you first.";
  };
  const { card, take } = gateCard(onSave, onLearn, exitsFor(h));
  h.set(openModal(card, take));
}

function openReview(): void {
  const h = holder();
  const onSave = (attack: string, error: HTMLElement) => {
    if (JG.isWeakTake(attack)) {
      error.textContent = "That isn't an objection yet. Say what a critic would attack, such as a claim the figures don't support.";
      return;
    }
    if (!addAndSend(REVIEW_REQUEST, h.mounted())) {
      error.textContent = "Couldn't add this to your message here. Ask the AI yourself to read your work as a critic would.";
      return;
    }
    openNote("The objection you expected", attack, "Compare it with the AI's list before this goes out.");
  };
  const { card, take } = reviewCard(onSave, exitsFor(h));
  h.set(openModal(card, take));
}

// A small card in the corner that stays while you read the answer.
function cornerCard(eyebrow: string, text: string, ...children: HTMLElement[]): Mounted {
  const closeButton = el("button", { type: "button", class: "jg-close", "aria-label": "Close", text: "×" });
  const card = el("div", { class: "jg-card jg-tracker", role: "region", "aria-label": "Sententia" },
    closeButton, el("p", { class: "jg-eyebrow", text: eyebrow }), el("p", { class: "jg-take", text }), ...children);
  const mounted = mount(card, "jg-corner");
  closeButton.addEventListener("click", () => mounted.host.remove());
  return mounted;
}

function openNote(eyebrow: string, text: string, note: string): void {
  cornerCard(eyebrow, text, el("p", { class: "jg-sub", text: note }));
}

// A small card that stays in the corner while you read the answer, to record agreement and your final choice.
function openTracker(id: string, take: string): void {
  const body = el("div", { class: "jg-steps" });
  cornerCard("Your view, written before the answer", take, body);
  const save = (event: JG.LogEvent) => { JG.append(event).catch(logError("save")); };
  const step = (question: string, choices: [string, () => void][]) => {
    body.replaceChildren(el("p", { class: "jg-label", text: question }),
      el("div", { class: "jg-actions" }, ...choices.map(([label, fn]) => button(label, false, fn))));
  };
  const done = () => body.replaceChildren(el("p", { class: "jg-sub", text: "Saved." }));
  const final = (f: JG.Final) => () => { save(JG.finalEvent(id, f)); done(); };
  const askFinal = () => step("After reading it, did you keep your view?", [
    ["Kept my view", final("kept")], ["Moved partway", final("partway")], ["Switched to the AI's", final("switched")],
  ]);
  step("Once the answer is in, did the AI agree with you?", [
    ["Yes", () => { save(JG.aiEvent(id, true)); done(); }], // nothing to switch to when it agreed
    ["No", () => { save(JG.aiEvent(id, false)); askFinal(); }],
  ]);
}

document.addEventListener("keydown", onKeydown, true);
document.addEventListener("click", onClick, true);
