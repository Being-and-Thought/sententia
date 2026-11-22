// Packs the built extension into a zip for the Chrome Web Store (also used for Edge) and one for Firefox:
// npm run package (from extension/). Needs the zip command, which macOS and Linux include.
import { execFileSync } from "node:child_process";
import { cpSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const FILES = ["manifest.json", "popup.html", "welcome.html", "drill.html", "panel.css", "icons", "build"];
const OUT = "dist";
// Firefox needs a fixed id to keep storage across updates, and its MV3 support for this extension starts at 128.
const GECKO = { id: "sententia@joe-speed.github.io", strict_min_version: "128.0" };

interface Manifest {
  version: string;
  background?: { service_worker?: string; scripts?: string[] };
  browser_specific_settings?: { gecko: typeof GECKO };
}

function pack(name: string, manifest: Manifest): void {
  const dir = join(OUT, name);
  mkdirSync(dir, { recursive: true });
  for (const f of FILES) cpSync(f, join(dir, f), { recursive: true });
  writeFileSync(join(dir, "manifest.json"), JSON.stringify(manifest, null, 2) + "\n");
  const zip = `sententia-${name}-${manifest.version}.zip`;
  execFileSync("zip", ["-qr", join("..", zip), "."], { cwd: dir });
  console.log(`${OUT}/${zip}`);
}

// Firefox runs background scripts as event pages rather than service workers.
function forFirefox(m: Manifest): Manifest {
  const worker = m.background?.service_worker;
  const background = worker ? { scripts: [worker] } : m.background;
  return { ...m, ...(background ? { background } : {}), browser_specific_settings: { gecko: GECKO } };
}

const manifest = JSON.parse(readFileSync("manifest.json", "utf8")) as Manifest;
rmSync(OUT, { recursive: true, force: true });
pack("chrome", manifest);
pack("firefox", forFirefox(manifest));
