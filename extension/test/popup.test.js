// The built popup against its own page, with chrome.storage faked: npm test (from extension/).
"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { webcrypto } = require("node:crypto");
const { JSDOM } = require("jsdom");

const EXT = path.join(__dirname, "..");
const tick = () => new Promise((resolve) => setTimeout(resolve, 0));
const commit = (id, ts, take) => ({ event: "commit", id, ts, task: "t", take, source: "browser" });

async function popup(events) {
  const html = fs.readFileSync(path.join(EXT, "popup.html"), "utf8").replace(/<script[^>]*><\/script>/, "");
  const dom = new JSDOM(html, { url: "chrome-extension://test/popup.html", runScripts: "outside-only" });
  const w = dom.window;
  const stored = { events };
  w.chrome = {
    storage: { local: {
      get: async (key) => (key in stored ? { [key]: structuredClone(stored[key]) } : {}),
      set: async (items) => { Object.assign(stored, structuredClone(items)); },
      remove: async (keys) => { for (const k of [keys].flat()) delete stored[k]; },
    } },
    runtime: { getManifest: () => ({ version: "9.9.9" }) },
  };
  Object.defineProperty(w, "crypto", { value: webcrypto });
  w.eval(fs.readFileSync(path.join(EXT, "build", "popup.js"), "utf8"));
  await tick();
  await tick();
  const button = (label) => [...w.document.querySelectorAll("button")].find((b) => b.textContent === label);
  return { w, stored, button, text: () => w.document.body.textContent };
}

test("the popup leads with your record and asks what you did after an answer", async () => {
  const answered = { event: "ai", id: "a1", ts: 10.5, ai_answer: "", agrees: false, judged_by: "person" };
  const p = await popup([commit("a1", 10, "stay, because of the runway"), answered, { event: "skip", id: "s1", ts: 11 }]);
  const tiles = [...p.w.document.querySelectorAll(".tile .l")].map((t) => t.textContent);
  assert.equal(tiles[0], "You thought first");
  assert.match(p.text(), /1 to note/);
  p.button("Kept my view").click();
  await tick();
  await tick();
  assert.equal(p.stored.events.at(-1).final, "kept");
  assert.match(p.text(), /You kept your view\./);
  assert.match(p.text(), /Version 9\.9\.9/);
  assert.deepEqual([...p.w.document.querySelectorAll("#sites input")].map((i) => i.checked), [true, true]);
});

test("Remove hides a decision, and importing a log adds only what is new", async () => {
  const agreed = { event: "ai", id: "a1", ts: 10.5, ai_answer: "", agrees: true, judged_by: "person" };
  const p = await popup([commit("a1", 10, "stay, because of the runway"), agreed]);
  assert.match(p.text(), /stay, because of the runway/);
  assert.doesNotMatch(p.text(), /to note/, "nothing to note when the AI agreed");
  assert.equal(p.button("Kept my view"), undefined);
  p.button("Remove").click();
  await tick();
  assert.match(p.text(), /stay, because of the runway/, "the first click only asks");
  p.button("Click again to remove").click();
  await tick();
  await tick();
  assert.doesNotMatch(p.text(), /stay, because of the runway/);
  assert.equal(p.stored.events.at(-1).event, "void");

  const body = [commit("b1", 5, "keep it, because it is paid off"), commit("a1", 10, "dup")]
    .map((e) => JSON.stringify(e)).join("\n") + "\nnot json\n";
  const file = { name: "log.jsonl", size: body.length, text: async () => body }; // jsdom's File has no text()
  const input = p.w.document.getElementById("import");
  Object.defineProperty(input, "files", { value: [file], configurable: true });
  input.dispatchEvent(new p.w.Event("change"));
  for (let i = 0; i < 5; i++) await tick();
  assert.match(p.w.document.getElementById("status").textContent, /Added 1 event/);
  assert.deepEqual(p.stored.events.map((e) => e.id), ["b1", "a1", "a1", "a1"], "kept in time order");
});

test("Delete all data needs a second click, and Cancel keeps everything", async () => {
  const p = await popup([commit("a1", 10, "stay, because of the runway")]);
  p.button("Delete all data").click();
  await tick();
  assert.equal(p.w.document.getElementById("confirm").hidden, false);
  assert.match(p.w.document.getElementById("confirm-text").textContent, /1 decision from this browser/);
  p.button("Cancel").click();
  assert.equal(p.stored.events.length, 1);
  p.button("Delete all data").click();
  await tick();
  p.button("Delete everything").click();
  await tick();
  await tick();
  assert.equal(p.stored.events, undefined);
  assert.match(p.w.document.getElementById("status").textContent, /deleted/);
});

test("with no record yet, the popup says so instead of showing empty figures", async () => {
  const p = await popup([]);
  assert.equal(p.w.document.querySelectorAll(".tile").length, 0);
  assert.match(p.w.document.getElementById("tiles").textContent, /No views written yet/);
});
