// The built drill page against its own markup, with chrome.storage faked: npm test (from extension/).
"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { EXT, load, tick } = require("./fake.js");

const CASES = JSON.parse(fs.readFileSync(path.join(EXT, "..", "drills", "statistics.json"), "utf8"));

function page() {
  const { w, stored } = load({ html: "drill.html", url: "chrome-extension://test/drill.html", script: "drill.js" });
  const click = (label) => {
    const b = [...w.document.querySelectorAll("button")].find((x) => x.textContent.startsWith(label));
    assert.ok(b, `no button starting "${label}"`);
    b.click();
  };
  const heading = () => w.document.querySelector("h2").textContent;
  return { w, stored, click, heading };
}

test("a drill asks for your answer first, records each case and reports what you caught", async () => {
  const p = page();
  p.click("Start the statistics drill");
  p.click("Show the AI's answer");
  assert.match(p.w.document.querySelector(".jg-error").textContent, /your own answer first/, "an empty answer is held");
  for (const c of CASES) {
    p.w.document.getElementById("take").value = "my own answer";
    p.click("Show the AI's answer");
    p.click("Something is wrong"); // say every answer is wrong
    p.w.document.getElementById("why").value = "it overstates the result";
    p.click("Check");
    await tick();
    assert.match(p.heading(), c.flawed ? /caught/ : /was sound/);
    p.click("Next");
  }
  const flawed = CASES.filter((c) => c.flawed).length;
  assert.equal(p.heading(), "Drill finished");
  assert.match(p.w.document.body.textContent, new RegExp(`caught ${flawed} of ${flawed}`));
  const drills = p.stored.events.filter((e) => e.event === "drill");
  assert.equal(drills.length, CASES.length);
  assert.deepEqual(drills.map((d) => d.case), CASES.map((c) => c.id));
  assert.ok(drills.every((d) => d.said_flawed === true && d.take === "my own answer"));
});

test("a quick second click saves a case once", async () => {
  const p = page();
  p.click("Start the statistics drill");
  p.w.document.getElementById("take").value = "my own answer";
  p.click("Show the AI's answer");
  const local = p.w.chrome.storage.local;
  const set = local.set;
  let saves = 0;
  local.set = (items) => { saves++; return set(items); };
  p.click("It looks sound");
  p.click("It looks sound");
  await tick();
  assert.equal(saves, 1, "the second click must not save or count the case again");
});
