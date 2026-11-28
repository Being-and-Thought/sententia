// Sententia core for the browser: trigger checks, the event log and stats.
// Mirrors sententia/trigger.py and ledger.py, and writes the same JSONL event format, so an exported log
// works with the Python CLI. Bundled into the content script and the popup, and loaded by the Python parity tests.
import { RULES } from "./rules.ts";

export type Winner = "me" | "ai" | "both" | "neither";
export type Final = "kept" | "partway" | "switched";
export type Level = "firm" | "normal" | "light";

export const WINNERS: readonly Winner[] = ["me", "ai", "both", "neither"];
export const FINALS: readonly Final[] = ["kept", "partway", "switched"];
export const EVENTS_KEY = "events";
export const ENABLED_KEY = "enabled";
export const SITES_KEY = "sites"; // per-site on/off, by hostname. A site missing from it is on.
export const SITE_HOSTS = ["chatgpt.com", "claude.ai"] as const; // must match manifest.json's matches
export type SiteHost = (typeof SITE_HOSTS)[number];
export const REVIEW_MARKER = RULES.review_marker;
export const EMPTY = RULES.empty; // shown before there is a record, the same text as the terminal

// One line of the log. Logs can be edited by hand or imported, so every field is checked by isEvent before use.
export interface LogEvent {
  event: string;
  id: string;
  ts: number;
  task?: string;
  take?: string;
  source?: string;
  confidence?: number;
  ai_answer?: string;
  agrees?: boolean | null;
  judged_by?: string;
  final?: Final;
  winner?: Winner;
  flawed?: boolean;
  said_flawed?: boolean;
  case?: string;
  objection?: string;
}

export interface DecisionRecord {
  id: string;
  created: number;
  task?: string;
  take?: string;
  source?: string;
  confidence?: number;
  agrees?: boolean | null;
  judged_by?: string;
  final?: Final;
  winner?: Winner;
}

export interface Band {
  band: string;
  n: number;
  right_pct: number | null;
  enough: boolean;
}

export interface Stats {
  decisions: number;
  thought_first_pct: number | null;
  compared_with_ai: number;
  independently_judged: number;
  agreed_with_ai_pct: number | null;
  resolved_disagreements: number;
  you_right_when_disagreeing_pct: number | null;
  finals_after_disagreeing: number;
  switched_after_disagreeing_pct: number | null;
  partway_after_disagreeing_pct: number | null;
  kept_after_disagreeing_pct: number | null;
  skipped: number;
  misfires: number;
  brier: number | null;
  brier_n: number;
  calibration: Band[];
  drills: { cases: number; flawed: number; caught_pct: number | null; false_alarm_pct: number | null };
  unresolved: string[];
}

const regex = (spec: { source: string; flags: string }) => new RegExp(spec.source, spec.flags);
const DECISION_CUES = regex(RULES.decision_cues);
const CODE_WORDS = regex(RULES.code_words);
const DEFERRAL = regex(RULES.deferral);
const REVIEW_CUES = regex(RULES.review_cues);
const L = RULES.levels;

const INDEPENDENT = ["judge", "person"]; // who decided whether the AI agreed, when it wasn't the AI itself
const DECISION_EVENTS = ["commit", "ai", "final", "resolve"]; // skips, misfires and drills are logged too
const VOID = "void"; // removes a decision from the record, for one saved by mistake
const TAKE_RIGHT: readonly Winner[] = ["me", "both"];
const CONFIDENCE_BUCKETS: readonly [number, number][] = [[0, 59], [60, 79], [80, 100]];
const MAX_EVENTS = 5000; // oldest events are dropped beyond this, keeping chrome.storage well under its quota
const MAX_TASK = 500;
const MAX_TAKE = 1000;
const MAX_IMPORT_LINES = 50_000;
const MAX_DRILL_TEXT = 1000;
const MAX_DRILL_CASES = 50; // the same limits as sententia/drill.py
const MAX_DRILL_FIELD = 4000;
const DRILL_FIELDS = ["id", "question", "ai_answer", "explanation"] as const;
export const SUMMARY_KEY = "sententia_summary";
const SUMMARY_VERSION = 1;
const SUMMARY_COUNTS = ["decisions", "compared", "agreed", "independently_judged", "finals_after_disagreeing",
  "switched", "partway", "skips", "scored", "brier_sum", "drill_flawed", "drill_caught", "drill_sound",
  "drill_false_alarm"] as const; // the same keys, in the same order, as COUNTS in sententia/team.py
const RECORD_KEYS = ["task", "take", "source", "confidence", "agrees", "judged_by", "final", "winner"] as const;

const wordCount = (text: string) => text.split(/\s+/).filter(Boolean).length;

export function isJudgementCall(prompt: string): boolean {
  if (wordCount(prompt) < RULES.min_prompt_words || CODE_WORDS.test(prompt)) return false;
  return DECISION_CUES.test(prompt);
}

// Asked for with the review marker, or work that is about to go out (unless it is code).
export function isReviewRequest(prompt: string): boolean {
  if (prompt.includes(RULES.review_marker)) return true;
  return REVIEW_CUES.test(prompt) && !CODE_WORDS.test(prompt);
}

export function isWeakTake(take: string): boolean {
  return wordCount(take) < RULES.min_take_words || DEFERRAL.test(take);
}

const newId = () => crypto.randomUUID().replace(/-/g, "").slice(0, 8);
const now = () => Date.now() / 1000;

export function commitEvent(task: string, take: string, confidence: number | null): LogEvent {
  if (!take.trim()) throw new Error("take must not be empty");
  if (confidence !== null && !isConfidence(confidence)) {
    throw new Error("confidence must be a whole number between 0 and 100");
  }
  const event: LogEvent = { event: "commit", id: newId(), ts: now(), task: task.slice(0, MAX_TASK),
    take: take.slice(0, MAX_TAKE), source: "browser" };
  if (confidence !== null) event.confidence = confidence;
  return event;
}

export function aiEvent(id: string, agrees: boolean): LogEvent {
  return { event: "ai", id, ts: now(), ai_answer: "", agrees, judged_by: "person" };
}

export function skipEvent(): LogEvent {
  return { event: "skip", id: newId(), ts: now(), source: "browser" };
}

// The gate held a message that wasn't a judgement call. Like a skip, nothing about the message is kept.
export function misfireEvent(): LogEvent {
  return { event: "misfire", id: newId(), ts: now(), source: "browser" };
}

// One error-drill case, like ledger.record_drill() in Python.
export function drillEvent(caseId: string, flawed: boolean, saidFlawed: boolean, take: string,
  objection: string): LogEvent {
  return { event: "drill", id: newId(), ts: now(), case: caseId.slice(0, 100), flawed, said_flawed: saidFlawed,
    take: take.slice(0, MAX_DRILL_TEXT), objection: objection.slice(0, MAX_DRILL_TEXT) };
}

export interface DrillCase { id: string; question: string; ai_answer: string; flawed: boolean; explanation: string }

// The cases in a drills file, checked like drill.load() in Python. Throws an Error naming the first problem.
export function parseDrills(text: string): DrillCase[] {
  let cases: unknown;
  try {
    cases = JSON.parse(text);
  } catch {
    throw new Error("That file isn't valid JSON.");
  }
  if (!Array.isArray(cases) || !cases.length) throw new Error("A drills file holds a list of cases.");
  if (cases.length > MAX_DRILL_CASES) throw new Error(`A drill can have at most ${MAX_DRILL_CASES} cases.`);
  cases.forEach((c: unknown, n) => {
    const o = (c ?? {}) as Record<string, unknown>;
    const ok = typeof c === "object" && typeof o.flawed === "boolean" && DRILL_FIELDS.every((f) =>
      typeof o[f] === "string" && (o[f] as string).trim() !== "" && (o[f] as string).length <= MAX_DRILL_FIELD);
    if (!ok) throw new Error(`Case ${n + 1} needs text for ${DRILL_FIELDS.join(", ")} and true or false for flawed.`);
  });
  return cases as DrillCase[];
}

export function voidEvent(id: string): LogEvent {
  return { event: VOID, id, ts: now() };
}

export function finalEvent(id: string, final: Final): LogEvent {
  return { event: "final", id, ts: now(), final };
}

export function resolveEvent(id: string, winner: Winner): LogEvent {
  return { event: "resolve", id, ts: now(), winner };
}

const isConfidence = (v: unknown) => Number.isInteger(v) && (v as number) >= 0 && (v as number) <= 100;

// The same checks as store.FIELDS in Python: an event with a field of the wrong shape is ignored entirely.
const FIELD_CHECKS: Record<string, (v: unknown) => boolean> = {
  take: (v) => typeof v === "string",
  confidence: isConfidence,
  agrees: (v) => v === null || typeof v === "boolean",
  final: (v) => FINALS.includes(v as Final),
  winner: (v) => WINNERS.includes(v as Winner),
};

export function isEvent(e: unknown): e is LogEvent {
  if (e === null || typeof e !== "object") return false;
  const o = e as Record<string, unknown>;
  if (typeof o.id !== "string" || typeof o.ts !== "number" || typeof o.event !== "string") return false;
  return Object.entries(FIELD_CHECKS).every(([k, check]) => !(k in o) || check(o[k]));
}

// One record per decision, like store.records() in Python. Records whose commit was dropped by the cap are skipped.
export function records(events: readonly LogEvent[]): DecisionRecord[] {
  const out = new Map<string, DecisionRecord>();
  const voided = new Set(events.filter((e) => isEvent(e) && e.event === VOID).map((e) => e.id));
  for (const e of events) {
    if (!isEvent(e) || !DECISION_EVENTS.includes(e.event) || voided.has(e.id)) continue;
    const r = out.get(e.id) ?? { id: e.id, created: e.ts };
    out.set(e.id, Object.assign(r, pick(e)));
  }
  return [...out.values()].filter((r) => typeof r.take === "string");
}

function pick(e: LogEvent): Partial<DecisionRecord> {
  const fields: Partial<DecisionRecord> = {};
  for (const k of RECORD_KEYS) if (e[k] !== undefined) Object.assign(fields, { [k]: e[k] });
  return fields;
}

// shortcut: rounds half up where Python's round() rounds half to even, so x.x5 values can differ by 0.1.
const pct = (n: number, d: number) => (d ? Math.round((1000 * n) / d) / 10 : null);
const count = <T>(xs: readonly T[], fn: (x: T) => boolean) => xs.filter(fn).length;
const tookRight = (r: DecisionRecord) => r.winner !== undefined && TAKE_RIGHT.includes(r.winner);

function calibration(rs: readonly DecisionRecord[]): Band[] {
  return CONFIDENCE_BUCKETS.map(([lo, hi]) => {
    const band = rs.filter((r) => r.winner !== undefined && r.confidence !== undefined
      && r.confidence >= lo && r.confidence <= hi);
    return { band: `${lo}-${hi}%`, n: band.length, right_pct: pct(count(band, tookRight), band.length),
      enough: band.length >= RULES.min_band_cases };
  });
}

// 0 is perfect, and 0.25 is what always saying 50% would score. Returns [score, number of decisions].
function brier(rs: readonly DecisionRecord[]): [number | null, number] {
  const scored = rs.filter((r) => r.winner !== undefined && r.confidence !== undefined);
  if (!scored.length) return [null, 0];
  const total = scored.reduce((sum, r) => sum + ((r.confidence ?? 0) / 100 - (tookRight(r) ? 1 : 0)) ** 2, 0);
  return [Math.round((1000 * total) / scored.length) / 1000, scored.length];
}

function drillStats(events: readonly LogEvent[]): Stats["drills"] {
  const drills = events.filter((e) => isEvent(e) && e.event === "drill");
  const flawed = drills.filter((d) => d.flawed === true);
  const sound = drills.filter((d) => d.flawed === false);
  return { cases: drills.length, flawed: flawed.length,
    caught_pct: pct(count(flawed, (d) => d.said_flawed === true), flawed.length),
    false_alarm_pct: pct(count(sound, (d) => d.said_flawed === true), sound.length) };
}

// 'firm', 'normal' or 'light', from the user's own record, like ledger.gate_level() in Python.
export function gateLevel(s: Stats): Level {
  const switchesOften = s.finals_after_disagreeing >= L.min_finals
    && (s.switched_after_disagreeing_pct ?? 0) >= L.firm_switch_pct;
  const scored = s.brier !== null && s.brier_n >= L.min_scored;
  if (switchesOften || (scored && (s.brier ?? 0) > L.firm_brier)) return "firm";
  if (scored && (s.brier ?? 1) <= L.light_brier) return "light";
  return "normal";
}

// When the gate steps back for a light record, it still asks for a view at most once in this long.
export const lightGapMs = () => L.light_gap_s * 1000;

// Same keys and meaning as ledger.stats() in Python.
export function stats(events: readonly LogEvent[]): Stats {
  const rs = records(events);
  const compared = rs.filter((r) => typeof r.agrees === "boolean");
  const disagreed = compared.filter((r) => !r.agrees && r.winner !== undefined);
  const finals = compared.filter((r) => !r.agrees && r.final !== undefined);
  const [brierScore, brierN] = brier(rs);
  const skipped = count(events, (e) => isEvent(e) && e.event === "skip");
  return {
    decisions: rs.length,
    thought_first_pct: pct(rs.length, rs.length + skipped),
    compared_with_ai: compared.length,
    independently_judged: count(compared, (r) => INDEPENDENT.includes(r.judged_by ?? "")),
    agreed_with_ai_pct: pct(count(compared, (r) => r.agrees === true), compared.length),
    resolved_disagreements: disagreed.length,
    you_right_when_disagreeing_pct: pct(count(disagreed, (r) => r.winner === "me"), disagreed.length),
    finals_after_disagreeing: finals.length,
    switched_after_disagreeing_pct: pct(count(finals, (r) => r.final === "switched"), finals.length),
    partway_after_disagreeing_pct: pct(count(finals, (r) => r.final === "partway"), finals.length),
    kept_after_disagreeing_pct: pct(count(finals, (r) => r.final === "kept"), finals.length),
    skipped,
    misfires: count(events, (e) => isEvent(e) && e.event === "misfire"),
    brier: brierScore,
    brier_n: brierN,
    calibration: calibration(rs),
    drills: drillStats(events),
    unresolved: rs.filter((r) => r.winner === undefined).map((r) => r.id),
  };
}

const month = (ts: number) => {
  const d = new Date(ts * 1000);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
};

// Monthly counts with nothing that identifies a decision, like team.summary() in Python, for sen team to combine.
type MonthCounts = Record<(typeof SUMMARY_COUNTS)[number], number>;

export function summary(events: readonly LogEvent[]): { [SUMMARY_KEY]: number; months: Record<string, MonthCounts> } {
  const months: Record<string, MonthCounts> = {};
  const at = (ts: number) => (months[month(ts)] ??=
    Object.fromEntries(SUMMARY_COUNTS.map((k) => [k, 0])) as MonthCounts);
  for (const r of records(events)) {
    const m = at(r.created);
    m.decisions++;
    if (typeof r.agrees === "boolean") {
      m.compared++;
      m.agreed += Number(r.agrees);
      m.independently_judged += Number(INDEPENDENT.includes(r.judged_by ?? ""));
      if (!r.agrees && r.final !== undefined) {
        m.finals_after_disagreeing++;
        m.switched += Number(r.final === "switched");
        m.partway += Number(r.final === "partway");
      }
    }
    if (r.winner !== undefined && r.confidence !== undefined) {
      m.scored++;
      m.brier_sum += (r.confidence / 100 - (tookRight(r) ? 1 : 0)) ** 2;
    }
  }
  for (const e of events) {
    if (!isEvent(e)) continue;
    if (e.event === "skip") at(e.ts).skips++;
    if (e.event === "drill" && typeof e.flawed === "boolean") {
      const m = at(e.ts);
      m[e.flawed ? "drill_flawed" : "drill_sound"]++;
      m[e.flawed ? "drill_caught" : "drill_false_alarm"] += Number(e.said_flawed === true);
    }
  }
  for (const m of Object.values(months)) m.brier_sum = Math.round(m.brier_sum * 1e4) / 1e4;
  const sorted = Object.fromEntries(Object.entries(months).sort(([a], [b]) => a.localeCompare(b)));
  return { [SUMMARY_KEY]: SUMMARY_VERSION, months: sorted };
}

export function toJsonl(events: readonly LogEvent[]): string {
  return events.filter(isEvent).map((e) => JSON.stringify(e)).join("\n") + "\n";
}

// The valid events in a JSONL log, such as one downloaded from here or written by the Python CLI.
export function parseJsonl(text: string): LogEvent[] {
  const out: LogEvent[] = [];
  for (const line of text.split("\n").slice(0, MAX_IMPORT_LINES)) {
    if (!line.trim()) continue;
    try {
      const e: unknown = JSON.parse(line);
      if (isEvent(e)) out.push(e);
    } catch {
      // a half-written or foreign line, skipped like the Python reader does
    }
  }
  return out;
}

const key = (e: LogEvent) => `${e.event}|${e.id}|${e.ts}`;

// The incoming events that aren't already in existing, each once.
export function newEvents(existing: readonly LogEvent[], incoming: readonly LogEvent[]): LogEvent[] {
  const seen = new Set(existing.map(key));
  const added: LogEvent[] = [];
  for (const e of incoming) {
    if (seen.has(key(e))) continue;
    seen.add(key(e));
    added.push(e);
  }
  return added;
}

// Adds a log's events to this browser's record in time order, keeping the newest within the cap.
// Returns how many were new.
export async function importEvents(text: string): Promise<number> {
  const existing = await loadEvents();
  const added = newEvents(existing, parseJsonl(text));
  const merged = [...existing, ...added].sort((a, b) => a.ts - b.ts).slice(-MAX_EVENTS);
  await chrome.storage.local.set({ [EVENTS_KEY]: merged });
  return added.length;
}

export async function clearEvents(): Promise<void> {
  await chrome.storage.local.remove(EVENTS_KEY);
}

export async function siteSettings(): Promise<Record<string, boolean>> {
  const got = await chrome.storage.local.get(SITES_KEY);
  const sites: unknown = got[SITES_KEY];
  if (sites === null || typeof sites !== "object") return {};
  return Object.fromEntries(Object.entries(sites).filter(([, on]) => typeof on === "boolean"));
}

export async function setSiteEnabled(host: string, on: boolean): Promise<void> {
  await chrome.storage.local.set({ [SITES_KEY]: { ...(await siteSettings()), [host]: on } });
}

export async function loadEvents(): Promise<LogEvent[]> {
  const got = await chrome.storage.local.get(EVENTS_KEY);
  const stored: unknown = got[EVENTS_KEY];
  return Array.isArray(stored) ? stored.filter(isEvent) : [];
}

// shortcut: read-modify-write without a lock. The page and the popup rarely write in the same instant.
export async function append(event: LogEvent): Promise<void> {
  const events = await loadEvents();
  events.push(event);
  await chrome.storage.local.set({ [EVENTS_KEY]: events.slice(-MAX_EVENTS) });
}

export async function isEnabled(): Promise<boolean> {
  const got = await chrome.storage.local.get(ENABLED_KEY);
  return got[ENABLED_KEY] !== false;
}

export async function setEnabled(on: boolean): Promise<void> {
  await chrome.storage.local.set({ [ENABLED_KEY]: on });
}
