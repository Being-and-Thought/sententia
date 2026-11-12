// Judgement Gate content script: stops a judgement-call message from sending until you have written your own view.
// Your view is stored in this browser only and is never put into the chat, so the AI cannot just agree with it.
"use strict";

(function (root) {
  const JG = root.JG;
  const doc = root.document;

  // shortcut: selectors for each site's composer and send button. Sites change their markup, so check these
  // first when the gate stops appearing, and add a site here to support it.
  const SITES = {
    "chatgpt.com": {
      composer: "#prompt-textarea",
      send: 'button[data-testid="send-button"], #composer-submit-button',
    },
    "claude.ai": {
      composer: 'div.ProseMirror[contenteditable="true"]',
      send: 'button[aria-label="Send message"], button[aria-label="Send Message"]',
    },
  };
  const FALLBACK = { composer: '[contenteditable="true"], textarea', send: 'button[type="submit"]' };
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
  const FIRM_VIEW = "Your record shows you often switch to the AI, so for now please pick how sure you are.";

  const site = SITES[root.location.hostname.replace(/^www\./, "")] || FALLBACK;
  const state = { enabled: true, bypass: false, gateOpen: false, answeredAt: 0, level: "normal", lastViewMs: 0 };

  // How hard the gate presses depends on your record, so keep it current as events are saved.
  async function loadRecord() {
    const events = await JG.loadEvents();
    state.level = JG.gateLevel(JG.stats(events));
    state.lastViewMs = Math.max(0, ...JG.records(events).map((r) => r.created * 1000));
  }

  JG.isEnabled().then((on) => { state.enabled = on; });
  loadRecord().catch((e) => console.error("Judgement Gate: could not read your record", e));
  root.chrome.storage.onChanged.addListener((changes) => {
    if (JG.ENABLED_KEY in changes) state.enabled = changes[JG.ENABLED_KEY].newValue !== false;
    if (JG.EVENTS_KEY in changes) loadRecord().catch((e) => console.error("Judgement Gate: could not read your record", e));
  });

  const textOf = (el) => (el.tagName === "TEXTAREA" ? el.value : el.innerText || el.textContent || "");
  const closest = (target, selector) => (target instanceof root.Element ? target.closest(selector) : null);

  function intercept(event, text) {
    if (state.bypass) return;
    if (state.gateOpen) {
      event.preventDefault();
      event.stopImmediatePropagation();
      return;
    }
    if (!state.enabled || (isFollowUp() && !text.includes(JG.REVIEW_MARKER))) return;
    const review = JG.isReviewRequest(text);
    if (!review && (!JG.isJudgementCall(text) || stepsBack())) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    if (review) openReview();
    else openGate(text);
  }

  // With a long, well-calibrated record the gate asks for a view at most once a day.
  function stepsBack() {
    return state.level === "light" && Date.now() - state.lastViewMs < JG.lightGapMs();
  }

  function isFollowUp() {
    const newChat = NEW_CHAT_PATHS.includes(root.location.pathname.replace(/\/$/, "") || "/");
    return !newChat && Date.now() - state.answeredAt < FOLLOW_UP_WINDOW_MS;
  }

  function onKeydown(event) {
    if (event.key !== "Enter" || event.shiftKey || event.isComposing) return;
    const composer = closest(event.target, site.composer);
    if (composer) intercept(event, textOf(composer));
  }

  function onClick(event) {
    if (!closest(event.target, site.send)) return;
    const composer = doc.querySelector(site.composer);
    if (composer) intercept(event, textOf(composer));
  }

  // Sends the message the gate stopped, letting it past the gate this once.
  function send() {
    state.answeredAt = Date.now();
    state.bypass = true;
    try {
      const button = doc.querySelector(site.send);
      const composer = doc.querySelector(site.composer);
      if (button) button.click();
      else if (composer) composer.dispatchEvent(new root.KeyboardEvent("keydown", { key: "Enter", bubbles: true }));
    } finally {
      state.bypass = false;
    }
  }

  // Adds text to the end of the message box. Returns false if the site's editor didn't accept it.
  function appendToComposer(text) {
    const composer = doc.querySelector(site.composer);
    if (!composer) return false;
    if (composer.tagName === "TEXTAREA") {
      composer.value += text;
      composer.dispatchEvent(new root.Event("input", { bubbles: true }));
      return true;
    }
    composer.focus();
    const range = doc.createRange();
    range.selectNodeContents(composer);
    range.collapse(false);
    const selection = root.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    // Rich editors such as ProseMirror only pick up text that comes through the browser's editing commands.
    return doc.execCommand("insertText", false, text);
  }

  function el(tag, attrs, ...children) {
    const node = doc.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (k === "text") node.textContent = v;
      else node.setAttribute(k, v);
    }
    node.append(...children);
    return node;
  }

  function mount(card, className) {
    const host = el("div", { "data-judgement-gate": "" });
    const shadow = host.attachShadow({ mode: "open" });
    shadow.append(el("link", { rel: "stylesheet", href: root.chrome.runtime.getURL("panel.css") }),
      el("div", { class: className }, card));
    doc.body.append(host);
    return { host, shadow };
  }

  function confidencePicker() {
    const group = el("div", { class: "jg-choices", role: "radiogroup", "aria-label": "How sure are you?" });
    let chosen = null;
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

  function button(label, primary, onClick) {
    const b = el("button", { type: "button", class: primary ? "jg-primary" : "jg-secondary", text: label });
    b.addEventListener("click", onClick);
    return b;
  }

  function keyHint(text) {
    return el("p", { class: "jg-keys", text });
  }

  function submitOnEnter(field, onSubmit) {
    field.addEventListener("keydown", (e) => {
      if (e.key !== "Enter" || e.shiftKey || e.isComposing) return;
      e.preventDefault();
      onSubmit();
    });
  }

  // Sits the card just above the site's message box, so it reads as part of the page. Centred if there's no room.
  function anchorToComposer(mounted) {
    const composer = doc.querySelector(site.composer);
    const rect = composer && composer.getBoundingClientRect();
    if (!rect || rect.top < MIN_ANCHOR_SPACE_PX) return;
    const wrap = mounted.shadow.querySelector(".jg-backdrop");
    wrap.classList.add("jg-anchored");
    wrap.style.paddingLeft = `${Math.max(16, rect.left)}px`;
    wrap.style.paddingBottom = `${root.innerHeight - rect.top + 12}px`;
    wrap.firstElementChild.style.width = `${Math.min(rect.width, 560)}px`;
  }

  function dialog(title, ...children) {
    return el("div", { class: "jg-card", role: "dialog", "aria-modal": "true", "aria-labelledby": "jg-title" },
      el("p", { class: "jg-eyebrow", text: "Judgement Gate" }), el("h2", { id: "jg-title", text: title }), ...children);
  }

  function gateCard(onSave, onLearn, onSkip) {
    const take = el("textarea", { id: "jg-take", rows: "3", placeholder: "I would ... because ..." });
    const picker = confidencePicker();
    const error = el("p", { class: "jg-error", role: "alert" });
    const sure = state.level === "firm" ? "How sure are you?" : "How sure are you? (optional)";
    const card = dialog("What would you do, and why?",
      el("p", { class: "jg-sub", text: "Write down your own view before the AI answers. It stays in this browser and the AI never sees it." }),
      el("label", { for: "jg-take", class: "jg-label", text: "Your view" }), take,
      el("p", { class: "jg-label", text: sure }), picker.group,
      el("p", { class: "jg-sub jg-hint", text: "Not sure enough to judge? Learn the basics first has the AI explain and test you before giving a view." }),
      error, el("div", { class: "jg-actions" },
        button("Save my view and send", true, () => onSave(take.value.trim(), picker.value(), error)),
        button("Learn the basics first", false, () => onLearn(error)), button("Skip", false, onSkip)),
      keyHint("Enter to save · Shift+Enter for a new line · Tab then 1–6 for how sure · Esc to go back"));
    submitOnEnter(take, () => onSave(take.value.trim(), picker.value(), error));
    card.addEventListener("keydown", (e) => {
      const n = Number(e.key);
      if (e.target === take || !Number.isInteger(n) || n < 1 || n > CONFIDENCE_CHOICES.length) return;
      picker.group.children[n - 1].click();
    });
    return { card, take };
  }

  function reviewCard(onSave, onSkip) {
    const attack = el("textarea", { id: "jg-take", rows: "3", placeholder: "A critic would say ... because ..." });
    const error = el("p", { class: "jg-error", role: "alert" });
    const card = dialog("What would a critical reader attack?",
      el("p", { class: "jg-sub", text: "Before this goes out, write the strongest objection a critic could raise. It stays in this browser, and the AI then reads your work as a critic would." }),
      el("label", { for: "jg-take", class: "jg-label", text: "The objection you expect" }), attack,
      error, el("div", { class: "jg-actions" },
        button("Save and ask for a critical read", true, () => onSave(attack.value.trim(), error)),
        button("Skip", false, onSkip)),
      keyHint("Enter to save · Shift+Enter for a new line · Esc to go back"));
    submitOnEnter(attack, () => onSave(attack.value.trim(), error));
    return { card, take: attack };
  }

  // Opens a card as a modal over the page, holding the message until the card is closed.
  function openModal(card, focus) {
    state.gateOpen = true;
    const mounted = mount(card, "jg-backdrop");
    anchorToComposer(mounted);
    mounted.shadow.addEventListener("keydown", (e) => {
      if (e.key === "Escape") closeModal(mounted);
      e.stopPropagation(); // keep the site's own shortcuts out of the panel
    });
    focus.focus();
    return mounted;
  }

  function closeModal(mounted) {
    state.gateOpen = false;
    mounted.host.remove();
  }

  function skipAndSend(mounted) {
    JG.append(JG.skipEvent()).catch((e) => console.error("Judgement Gate: could not save", e));
    closeModal(mounted);
    send();
  }

  // Adds a request to the message and sends it after the editor has caught up. Returns false if the site refused it.
  function addAndSend(text, mounted) {
    if (!appendToComposer(text)) return false;
    closeModal(mounted);
    root.setTimeout(send, LEARN_SEND_DELAY_MS);
    return true;
  }

  function openGate(prompt) {
    let mounted = null;
    const onSave = (take, confidence, error) => {
      if (JG.isWeakTake(take)) {
        error.textContent = WEAK_VIEW;
        return;
      }
      if (state.level === "firm" && confidence === null) {
        error.textContent = FIRM_VIEW;
        return;
      }
      const event = JG.commitEvent(prompt, take, confidence);
      JG.append(event).catch((e) => console.error("Judgement Gate: could not save your view", e));
      closeModal(mounted);
      openTracker(event.id, take);
      send();
    };
    const onLearn = (error) => {
      if (addAndSend(LEARN_REQUEST, mounted)) return;
      error.textContent = "Couldn't add this to your message here. Ask the AI yourself to explain the basics and test you first.";
    };
    const { card, take } = gateCard(onSave, onLearn, () => skipAndSend(mounted));
    mounted = openModal(card, take);
  }

  function openReview() {
    let mounted = null;
    const onSave = (attack, error) => {
      if (JG.isWeakTake(attack)) {
        error.textContent = "That isn't an objection yet. Say what a critic would attack, such as a claim the figures don't support.";
        return;
      }
      if (!addAndSend(REVIEW_REQUEST, mounted)) {
        error.textContent = "Couldn't add this to your message here. Ask the AI yourself to read your work as a critic would.";
        return;
      }
      openNote("The objection you expected", attack, "Compare it with the AI's list before this goes out.");
    };
    const { card, take } = reviewCard(onSave, () => skipAndSend(mounted));
    mounted = openModal(card, take);
  }

  // A small card in the corner that stays while you read the answer.
  function cornerCard(eyebrow, text, ...children) {
    const closeButton = el("button", { type: "button", class: "jg-close", "aria-label": "Close", text: "×" });
    const card = el("div", { class: "jg-card jg-tracker", role: "region", "aria-label": "Judgement Gate" },
      closeButton, el("p", { class: "jg-eyebrow", text: eyebrow }), el("p", { class: "jg-take", text }), ...children);
    const mounted = mount(card, "jg-corner");
    closeButton.addEventListener("click", () => mounted.host.remove());
    return mounted;
  }

  function openNote(eyebrow, text, note) {
    cornerCard(eyebrow, text, el("p", { class: "jg-sub", text: note }));
  }

  // A small card that stays in the corner while you read the answer, to record agreement and your final choice.
  function openTracker(id, take) {
    const body = el("div", { class: "jg-steps" });
    cornerCard("Your view, written before the answer", take, body);
    const save = (event) => JG.append(event).catch((e) => console.error("Judgement Gate: could not save", e));
    const step = (question, choices) => {
      body.replaceChildren(el("p", { class: "jg-label", text: question }),
        el("div", { class: "jg-actions" }, ...choices.map(([label, fn]) => button(label, false, fn))));
    };
    const done = () => body.replaceChildren(el("p", { class: "jg-sub", text: "Saved. Once you know how it turned out, record who was right from the toolbar button." }));
    const askFinal = () => step("After reading it, did you keep your view?", [
      ["Kept my view", () => { save(JG.finalEvent(id, "kept")); done(); }],
      ["Moved partway", () => { save(JG.finalEvent(id, "partway")); done(); }],
      ["Switched to the AI's", () => { save(JG.finalEvent(id, "switched")); done(); }],
    ]);
    step("Once the answer is in, did the AI agree with you?", [
      ["Yes", () => { save(JG.aiEvent(id, true)); done(); }], // nothing to switch to when it agreed
      ["No", () => { save(JG.aiEvent(id, false)); askFinal(); }],
    ]);
  }

  doc.addEventListener("keydown", onKeydown, true);
  doc.addEventListener("click", onClick, true);
})(globalThis);
