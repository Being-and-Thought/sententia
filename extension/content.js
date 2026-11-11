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
  // After a view or a skip, follow-ups in the same chat aren't gated again for this long, matching the Python hook.
  const FOLLOW_UP_WINDOW_MS = 30 * 60 * 1000;
  const NEW_CHAT_PATHS = ["/", "/new"]; // ChatGPT and Claude's empty-chat pages: a new conversation is gated afresh
  // Added to your message when you choose to learn first. Unlike your view, this is meant for the AI.
  const LEARN_REQUEST = "\n\nBefore giving your view or a recommendation, explain the few ideas I need to judge this "
    + "well in under 200 words and name one or two reputable sources. Then ask me three short questions to check I "
    + "understand, and wait for my answers before telling me what you think.";
  const LEARN_SEND_DELAY_MS = 100; // rich editors update their state after the insert, so the send waits briefly

  const site = SITES[root.location.hostname.replace(/^www\./, "")] || FALLBACK;
  const state = { enabled: true, bypass: false, gateOpen: false, answeredAt: 0 };

  JG.isEnabled().then((on) => { state.enabled = on; });
  root.chrome.storage.onChanged.addListener((changes) => {
    if (JG.ENABLED_KEY in changes) state.enabled = changes[JG.ENABLED_KEY].newValue !== false;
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
    if (!state.enabled || isFollowUp() || !JG.isJudgementCall(text)) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    openGate(text);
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

  function gateCard(onSave, onLearn, onSkip) {
    const take = el("textarea", { id: "jg-take", rows: "3", placeholder: "I would ... because ..." });
    const picker = confidencePicker();
    const error = el("p", { class: "jg-error", role: "alert" });
    const save = el("button", { type: "button", class: "jg-primary", text: "Save my view and send" });
    const learn = el("button", { type: "button", class: "jg-secondary", text: "Learn the basics first" });
    const skip = el("button", { type: "button", class: "jg-secondary", text: "Skip" });
    save.addEventListener("click", () => onSave(take.value.trim(), picker.value(), error));
    learn.addEventListener("click", () => onLearn(error));
    skip.addEventListener("click", onSkip);
    const card = el("div", { class: "jg-card", role: "dialog", "aria-modal": "true", "aria-labelledby": "jg-title" },
      el("p", { class: "jg-eyebrow", text: "Judgement Gate" }),
      el("h2", { id: "jg-title", text: "What would you do, and why?" }),
      el("p", { class: "jg-sub", text: "This looks like a judgement call. Before the AI answers, ask whether it needs deciding now, then write down your own view. It stays in this browser and is not sent to the AI." }),
      el("label", { for: "jg-take", class: "jg-label", text: "Your view" }), take,
      el("p", { class: "jg-label", text: "How sure are you? (optional)" }), picker.group,
      el("p", { class: "jg-sub jg-hint", text: "Not sure you know enough to judge yet? Learn the basics first asks the AI to explain them and test you before it gives a view." }),
      error, el("div", { class: "jg-actions" }, save, learn, skip));
    return { card, take };
  }

  function openGate(prompt) {
    state.gateOpen = true;
    let mounted = null;
    const close = () => {
      state.gateOpen = false;
      mounted.host.remove();
    };
    const onSave = (take, confidence, error) => {
      if (JG.isWeakTake(take)) {
        error.textContent = "That isn't a view yet. Say what you would do and why, in a sentence. If you're unsure, write your best guess, since a guess you can check later teaches you more than none.";
        return;
      }
      const event = JG.commitEvent(prompt, take, confidence);
      JG.append(event).catch((e) => console.error("Judgement Gate: could not save your view", e));
      close();
      openTracker(event.id, take);
      send();
    };
    const onLearn = (error) => {
      if (!appendToComposer(LEARN_REQUEST)) {
        error.textContent = "Couldn't add the request to your message on this site. You can ask the AI yourself to explain the basics and test you before it gives a view.";
        return;
      }
      close();
      root.setTimeout(send, LEARN_SEND_DELAY_MS);
    };
    const { card, take } = gateCard(onSave, onLearn, () => { close(); send(); });
    mounted = mount(card, "jg-backdrop");
    mounted.shadow.addEventListener("keydown", (e) => {
      if (e.key === "Escape") close();
      e.stopPropagation(); // keep the site's own shortcuts out of the panel
    });
    take.focus();
  }

  // A small card that stays in the corner while you read the answer, to record agreement and your final choice.
  function openTracker(id, take) {
    const body = el("div", { class: "jg-steps" });
    const closeButton = el("button", { type: "button", class: "jg-close", "aria-label": "Close", text: "×" });
    const card = el("div", { class: "jg-card jg-tracker", role: "region", "aria-label": "Judgement Gate" },
      closeButton, el("p", { class: "jg-eyebrow", text: "Your view, written before the answer" }),
      el("p", { class: "jg-take", text: take }), body);
    const mounted = mount(card, "jg-corner");
    closeButton.addEventListener("click", () => mounted.host.remove());
    const save = (event) => JG.append(event).catch((e) => console.error("Judgement Gate: could not save", e));
    const step = (question, choices) => {
      body.replaceChildren(el("p", { class: "jg-label", text: question }),
        el("div", { class: "jg-actions" }, ...choices.map(([label, fn]) => {
          const b = el("button", { type: "button", class: "jg-secondary", text: label });
          b.addEventListener("click", fn);
          return b;
        })));
    };
    const done = () => body.replaceChildren(el("p", { class: "jg-sub", text: "Saved. Once you know how it turned out, record who was right from the Judgement Gate button in your toolbar." }));
    const askFinal = () => step("After reading it, did you keep your view?", [
      ["Kept my view", () => { save(JG.finalEvent(id, "kept")); done(); }],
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
