// The built content script against a fake chat page: npm test (from extension/), which builds first.
"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { webcrypto } = require("node:crypto");
const { JSDOM } = require("jsdom");

const EXT = path.join(__dirname, "..");
const GATED = "should I accept the job offer from the startup or stay where I am";
const TICK_MS = 0;
const tick = () => new Promise((resolve) => setTimeout(resolve, TICK_MS));

function page(text, chatPath = "/c/1", events = undefined) {
  const dom = new JSDOM(
    `<body><div id="prompt-textarea" contenteditable="true">${text}</div>
     <button data-testid="send-button">Send</button></body>`,
    { url: `https://chatgpt.com${chatPath}`, runScripts: "outside-only" });
  const w = dom.window;
  const stored = events ? { events } : {};
  const listeners = [];
  w.chrome = {
    storage: {
      local: {
        get: async (key) => (key in stored ? { [key]: structuredClone(stored[key]) } : {}),
        set: async (items) => {
          Object.assign(stored, structuredClone(items));
          const changes = Object.fromEntries(Object.entries(items).map(([k, v]) => [k, { newValue: v }]));
          for (const fn of listeners) fn(changes);
        },
      },
      onChanged: { addListener: (fn) => listeners.push(fn) },
    },
    runtime: { getURL: (p) => `chrome-extension://test/${p}` },
  };
  Object.defineProperty(w, "crypto", { value: webcrypto });
  w.eval(fs.readFileSync(path.join(EXT, "build", "content.js"), "utf8")); // built by npm test
  const sent = [];
  w.document.querySelector("[data-testid=send-button]").addEventListener("click", () => sent.push("click"));
  const shadow = () => w.document.querySelector("[data-sententia]")?.shadowRoot ?? null;
  const button = (label) => [...shadow().querySelectorAll("button")].find((b) => b.textContent === label);
  const send = () => w.document.querySelector("[data-testid=send-button]").click();
  return { w, dom, stored, sent, shadow, button, send };
}

test("a message that isn't a judgement call sends normally", async () => {
  const p = page("fix the typo in my cover letter");
  await tick();
  p.send();
  assert.deepEqual(p.sent, ["click"]);
  assert.equal(p.shadow(), null);
});

test("a judgement call is held until you write a real view, which is saved but never sent", async () => {
  const p = page(GATED);
  await tick();
  p.send();
  assert.deepEqual(p.sent, [], "the site never saw the click");
  const take = p.shadow().querySelector("textarea");
  assert.ok(take, "the gate panel is open");

  p.send();
  assert.deepEqual(p.sent, [], "a second click while the panel is open is also held");

  take.value = "not sure";
  p.button("Save my view and send").click();
  assert.match(p.shadow().querySelector(".jg-error").textContent, /isn't a view yet/);
  assert.deepEqual(p.sent, []);

  take.value = "stay, because the startup only has six months of runway";
  p.button("80%").click();
  p.button("Save my view and send").click();
  await tick();
  assert.deepEqual(p.sent, ["click"], "the original message is sent once");
  assert.ok(!p.w.document.querySelector("#prompt-textarea").textContent.includes("runway"), "the view is not in the chat");
  const [commit] = p.stored.events;
  assert.equal(commit.take, "stay, because the startup only has six months of runway");
  assert.equal(commit.confidence, 80);
  assert.equal(commit.task, GATED);

  p.button("No").click();
  await tick();
  p.button("Switched to the AI's").click();
  await tick();
  assert.deepEqual(p.stored.events.map((e) => e.event), ["commit", "ai", "final"]);
  assert.equal(p.stored.events[1].agrees, false);
  assert.equal(p.stored.events[2].final, "switched");
});

test("Enter in the composer is held the same way, and Escape closes without sending", async () => {
  const p = page(GATED);
  await tick();
  const composer = p.w.document.querySelector("#prompt-textarea");
  const enter = new p.w.KeyboardEvent("keydown", { key: "Enter", bubbles: true, cancelable: true });
  composer.dispatchEvent(enter);
  assert.equal(enter.defaultPrevented, true);
  p.shadow().querySelector("textarea").dispatchEvent(new p.w.KeyboardEvent("keydown", { key: "Escape", bubbles: true, composed: true }));
  assert.equal(p.shadow(), null);
  assert.deepEqual(p.sent, []);
});

test("Skip sends the message and logs only that a skip happened, and turning the gate off lets everything through", async () => {
  const p = page(GATED, "/"); // a new-chat page, so the second send isn't treated as a follow-up
  await tick();
  p.send();
  p.button("Skip").click();
  assert.deepEqual(p.sent, ["click"]);
  await tick();
  assert.deepEqual(p.stored.events.map((e) => [e.event, e.source]), [["skip", "browser"]]);
  assert.ok(!JSON.stringify(p.stored.events).includes("startup"), "nothing about the message is kept");

  await p.w.chrome.storage.local.set({ enabled: false });
  p.send();
  assert.deepEqual(p.sent, ["click", "click"]);
  assert.equal(p.shadow(), null);
});

test("follow-ups in the same chat aren't gated again, but a new chat is", async () => {
  const p = page(GATED, "/");
  await tick();
  p.send();
  p.button("Skip").click();
  assert.deepEqual(p.sent, ["click"]);

  p.dom.reconfigure({ url: "https://chatgpt.com/c/abc" }); // the site moves to the conversation's own page
  p.send();
  assert.deepEqual(p.sent, ["click", "click"], "a follow-up in the conversation goes straight through");
  assert.equal(p.shadow(), null);

  p.dom.reconfigure({ url: "https://chatgpt.com/" }); // a new chat
  p.send();
  assert.deepEqual(p.sent, ["click", "click"]);
  assert.ok(p.shadow().querySelector("textarea"), "a judgement call in a new chat is gated");
});

test("Learn the basics first adds a request to the message and sends it, without saving a view", async () => {
  const p = page(GATED, "/");
  await tick();
  const composer = p.w.document.querySelector("#prompt-textarea");
  // jsdom has no editing commands, so stand in for the browser's insertText.
  p.w.document.execCommand = (command, _ui, text) => {
    composer.textContent += text;
    return command === "insertText";
  };
  p.send();
  p.button("Learn the basics first").click();
  assert.equal(p.shadow(), null, "the panel closes");
  await new Promise((resolve) => setTimeout(resolve, 150));
  assert.deepEqual(p.sent, ["click"]);
  assert.match(composer.textContent, /^should I accept.*three short questions/s);
  assert.equal(p.stored.events, undefined);
});

test("if the site's editor rejects the request, nothing is sent and you are told why", async () => {
  const p = page(GATED, "/");
  await tick();
  p.w.document.execCommand = () => false;
  p.send();
  p.button("Learn the basics first").click();
  await new Promise((resolve) => setTimeout(resolve, 150));
  assert.deepEqual(p.sent, []);
  assert.match(p.shadow().querySelector(".jg-error").textContent, /Couldn't add this/);
});

const DRAFT = "about to publish my report on clinic wait times, can you tidy the intro";
const day = 24 * 3600;

// A record of n decisions, each resolved, for seeding the gate level.
function history(n, { final, agrees = false, winner, confidence, ageS = 0 }) {
  const ts = Date.now() / 1000 - ageS;
  return Array.from({ length: n }, (_, i) => [
    { event: "commit", id: `h${i}`, ts, task: "t", take: "a take of several words", source: "browser",
      ...(confidence ? { confidence } : {}) },
    { event: "ai", id: `h${i}`, ts, ai_answer: "", agrees, judged_by: "person" },
    ...(final ? [{ event: "final", id: `h${i}`, ts, final }] : []),
    ...(winner ? [{ event: "resolve", id: `h${i}`, ts, winner }] : []),
  ]).flat();
}

test("work about to go out asks for the expected objection, then asks the AI for a critical read without it", async () => {
  const p = page(DRAFT, "/");
  await tick();
  const composer = p.w.document.querySelector("#prompt-textarea");
  p.w.document.execCommand = (command, _ui, text) => {
    composer.textContent += text;
    return command === "insertText";
  };
  p.send();
  assert.deepEqual(p.sent, []);
  const attack = p.shadow().querySelector("textarea");
  attack.value = "too short";
  p.button("Save and ask for a critical read").click();
  assert.match(p.shadow().querySelector(".jg-error").textContent, /isn't an objection/);
  attack.value = "the sample of forty patients is too small to support the claim";
  p.button("Save and ask for a critical read").click();
  await new Promise((resolve) => setTimeout(resolve, 150));
  assert.deepEqual(p.sent, ["click"]);
  assert.match(composer.textContent, /critical reader who wants it to fail/);
  assert.ok(!composer.textContent.includes("forty patients"), "your expected objection is not sent");
  assert.match(p.shadow().querySelector(".jg-take").textContent, /forty patients/);
  assert.equal(p.stored.events, undefined, "a review is not a decision");
});

test("Moved partway is recorded after a disagreement", async () => {
  const p = page(GATED);
  await tick();
  p.send();
  p.shadow().querySelector("textarea").value = "stay, because the startup only has six months of runway";
  p.button("Save my view and send").click();
  await tick();
  p.button("No").click();
  await tick();
  p.button("Moved partway").click();
  await tick();
  assert.deepEqual(p.stored.events.map((e) => e.final).filter(Boolean), ["partway"]);
});

test("a record of often switching to the AI makes how sure you are required", async () => {
  const p = page(GATED, "/c/1", history(5, { final: "switched" }));
  await tick();
  p.send();
  p.shadow().querySelector("textarea").value = "stay, because the startup only has six months of runway";
  p.button("Save my view and send").click();
  assert.match(p.shadow().querySelector(".jg-error").textContent, /pick how sure you are/);
  p.button("70%").click();
  p.button("Save my view and send").click();
  await tick();
  assert.deepEqual(p.sent, ["click"]);
});

test("a long, well-calibrated record means the gate asks at most once a day", async () => {
  const calibrated = { agrees: true, winner: "me", confidence: 90 };
  const stale = page(GATED, "/", history(20, { ...calibrated, ageS: 3 * day }));
  await tick();
  stale.send();
  assert.ok(stale.shadow(), "no view given today, so the gate still asks");
  const today = page(GATED, "/", history(20, { ...calibrated, ageS: 60 }));
  await tick();
  today.send();
  assert.deepEqual(today.sent, ["click"]);
  assert.equal(today.shadow(), null);
});

test("in the panel, Enter saves and sends, Shift+Enter doesn't, and number keys pick how sure you are", async () => {
  const p = page(GATED);
  await tick();
  p.send();
  const take = p.shadow().querySelector("textarea");
  take.value = "stay, because the startup only has six months of runway";
  const key = (target, init) => target.dispatchEvent(new p.w.KeyboardEvent("keydown", { bubbles: true, cancelable: true, ...init }));
  key(take, { key: "Enter", shiftKey: true });
  assert.ok(p.shadow().querySelector("textarea"), "Shift+Enter leaves the panel open");
  key(p.button("Skip"), { key: "4" }); // focus outside the text box, so 4 picks the fourth choice
  key(take, { key: "Enter" });
  await tick();
  assert.deepEqual(p.sent, ["click"]);
  assert.equal(p.stored.events[0].confidence, 80);
});

test("Not a judgement call sends the message and logs a misfire, which isn't counted as a skip", async () => {
  const p = page(GATED, "/");
  await tick();
  p.send();
  p.button("Not a judgement call").click();
  assert.deepEqual(p.sent, ["click"]);
  await tick();
  assert.deepEqual(p.stored.events.map((e) => [e.event, e.source]), [["misfire", "browser"]]);
  assert.ok(!JSON.stringify(p.stored.events).includes("startup"), "nothing about the message is kept");
});

test("turning a site off in settings lets its messages through", async () => {
  const p = page(GATED, "/");
  await tick();
  await p.w.chrome.storage.local.set({ sites: { "chatgpt.com": false } });
  await tick();
  p.send();
  assert.deepEqual(p.sent, ["click"]);
  assert.equal(p.shadow(), null);
});

test("Tab stays inside the panel, and closing it returns focus to the message box", async () => {
  const p = page(GATED, "/");
  await tick();
  p.send();
  const shadow = p.shadow();
  const controls = [...shadow.querySelectorAll(".jg-card button, .jg-card textarea")];
  controls.at(-1).focus();
  const tab = new p.w.KeyboardEvent("keydown", { key: "Tab", bubbles: true, cancelable: true });
  controls.at(-1).dispatchEvent(tab);
  assert.ok(tab.defaultPrevented, "Tab from the last control is caught");
  assert.equal(shadow.activeElement, controls[0], "and wraps to the first");
  assert.equal(shadow.querySelector("[role=dialog]").getAttribute("aria-describedby"), "jg-sub");
  shadow.activeElement.dispatchEvent(new p.w.KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
  assert.equal(p.w.document.activeElement, p.w.document.querySelector("#prompt-textarea"));
});
