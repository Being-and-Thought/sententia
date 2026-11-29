// A JSDOM page running one of the extension's built scripts, with chrome.storage faked. Shared by the tests.
"use strict";
const fs = require("node:fs");
const path = require("node:path");
const { webcrypto } = require("node:crypto");
const { JSDOM } = require("jsdom");

const EXT = path.join(__dirname, "..");
const tick = () => new Promise((resolve) => setTimeout(resolve, 0));

// html is markup, or the file name of one of the extension's pages. script is the built file to run in it.
function load({ html, url, script, stored = {}, runtime = {} }) {
  const markup = html.endsWith(".html")
    ? fs.readFileSync(path.join(EXT, html), "utf8").replace(/<script[^>]*><\/script>/, "")
    : html;
  const dom = new JSDOM(markup, { url, runScripts: "outside-only" });
  const w = dom.window;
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
        remove: async (keys) => { for (const k of [keys].flat()) delete stored[k]; },
      },
      onChanged: { addListener: (fn) => listeners.push(fn) },
    },
    runtime,
  };
  Object.defineProperty(w, "crypto", { value: webcrypto });
  w.eval(fs.readFileSync(path.join(EXT, "build", script), "utf8")); // built by npm test
  return { dom, w, stored };
}

module.exports = { EXT, load, tick };
