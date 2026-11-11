// Judgement Gate core for the browser: trigger checks, the event log and stats.
// Mirrors judgement_gate/trigger.py and ledger.py, and writes the same JSONL event format, so an exported log
// works with the Python CLI. Loaded by the content script, the popup and the Node tests.
"use strict";

(function (root) {
  const R = root.JG_RULES;
  const regex = (spec) => new RegExp(spec.source, spec.flags);
  const DECISION_CUES = regex(R.decision_cues);
  const CODE_WORDS = regex(R.code_words);
  const DEFERRAL = regex(R.deferral);
  const REVIEW_CUES = regex(R.review_cues);
  const L = R.levels;

  const WINNERS = ["me", "ai", "both", "neither"];
  const FINALS = ["kept", "partway", "switched"];
  const INDEPENDENT = ["judge", "person"]; // who decided whether the AI agreed, when it wasn't the AI itself
  const DECISION_EVENTS = ["commit", "ai", "final", "resolve"]; // skips and drills are logged too, but aren't decisions
  const TAKE_RIGHT = ["me", "both"];
  const CONFIDENCE_BUCKETS = [[0, 59], [60, 79], [80, 100]];
  const MAX_EVENTS = 5000; // oldest events are dropped beyond this, keeping chrome.storage well under its quota
  const MAX_TASK = 500;
  const MAX_TAKE = 1000;
  const EVENTS_KEY = "events";
  const ENABLED_KEY = "enabled";

  const wordCount = (text) => text.split(/\s+/).filter(Boolean).length;

  function isJudgementCall(prompt) {
    if (wordCount(prompt) < R.min_prompt_words || CODE_WORDS.test(prompt)) return false;
    return DECISION_CUES.test(prompt);
  }

  // Asked for with the review marker, or work that is about to go out (unless it is code).
  function isReviewRequest(prompt) {
    if (prompt.includes(R.review_marker)) return true;
    return REVIEW_CUES.test(prompt) && !CODE_WORDS.test(prompt);
  }

  function isWeakTake(take) {
    return wordCount(take) < R.min_take_words || DEFERRAL.test(take);
  }

  function newId() {
    return root.crypto.randomUUID().replace(/-/g, "").slice(0, 8);
  }

  const now = () => Date.now() / 1000;

  function commitEvent(task, take, confidence) {
    if (!take.trim()) throw new Error("take must not be empty");
    if (confidence !== null && !(Number.isInteger(confidence) && confidence >= 0 && confidence <= 100)) {
      throw new Error("confidence must be a whole number between 0 and 100");
    }
    const event = { event: "commit", id: newId(), ts: now(), task: task.slice(0, MAX_TASK),
      take: take.slice(0, MAX_TAKE), source: "browser" };
    if (confidence !== null) event.confidence = confidence;
    return event;
  }

  function aiEvent(id, agrees) {
    if (typeof agrees !== "boolean") throw new Error("agrees must be true or false");
    return { event: "ai", id, ts: now(), ai_answer: "", agrees, judged_by: "person" };
  }

  function skipEvent() {
    return { event: "skip", id: newId(), ts: now(), source: "browser" };
  }

  function finalEvent(id, final) {
    if (!FINALS.includes(final)) throw new Error(`final must be one of ${FINALS.join(", ")}`);
    return { event: "final", id, ts: now(), final };
  }

  function resolveEvent(id, winner) {
    if (!WINNERS.includes(winner)) throw new Error(`winner must be one of ${WINNERS.join(", ")}`);
    return { event: "resolve", id, ts: now(), winner };
  }

  function isEvent(e) {
    return e !== null && typeof e === "object" && typeof e.id === "string" && typeof e.ts === "number";
  }

  // One record per decision, like store.records() in Python. Records whose commit was dropped by the cap are skipped.
  function records(events) {
    const out = new Map();
    for (const e of events) {
      if (!isEvent(e) || !DECISION_EVENTS.includes(e.event)) continue;
      if (!out.has(e.id)) out.set(e.id, { created: e.ts });
      const r = out.get(e.id);
      for (const [k, v] of Object.entries(e)) if (k !== "event") r[k] = v;
    }
    return [...out.values()].filter((r) => typeof r.take === "string");
  }

  // shortcut: rounds half up where Python's round() rounds half to even, so x.x5 values can differ by 0.1.
  const pct = (n, d) => (d ? Math.round((1000 * n) / d) / 10 : null);
  const count = (rs, fn) => rs.filter(fn).length;

  function calibration(rs) {
    return CONFIDENCE_BUCKETS.map(([lo, hi]) => {
      const band = rs.filter((r) => "winner" in r && typeof r.confidence === "number" && r.confidence >= lo && r.confidence <= hi);
      return { band: `${lo}-${hi}%`, n: band.length, right_pct: pct(count(band, (r) => TAKE_RIGHT.includes(r.winner)), band.length),
        enough: band.length >= R.min_band_cases };
    });
  }

  // 0 is perfect, and 0.25 is what always saying 50% would score. Returns [score, number of decisions].
  function brier(rs) {
    const scored = rs.filter((r) => "winner" in r && Number.isInteger(r.confidence));
    if (!scored.length) return [null, 0];
    const total = scored.reduce((sum, r) => sum + (r.confidence / 100 - (TAKE_RIGHT.includes(r.winner) ? 1 : 0)) ** 2, 0);
    return [Math.round((1000 * total) / scored.length) / 1000, scored.length];
  }

  function drillStats(events) {
    const drills = events.filter((e) => isEvent(e) && e.event === "drill");
    const flawed = drills.filter((d) => d.flawed === true);
    const sound = drills.filter((d) => d.flawed === false);
    return { cases: drills.length, flawed: flawed.length,
      caught_pct: pct(count(flawed, (d) => d.said_flawed === true), flawed.length),
      false_alarm_pct: pct(count(sound, (d) => d.said_flawed === true), sound.length) };
  }

  // 'firm', 'normal' or 'light', from the user's own record, like ledger.gate_level() in Python.
  function gateLevel(s) {
    const switchesOften = s.finals_after_disagreeing >= L.min_finals && s.switched_after_disagreeing_pct >= L.firm_switch_pct;
    const scored = s.brier_n >= L.min_scored;
    if (switchesOften || (scored && s.brier > L.firm_brier)) return "firm";
    if (scored && s.brier <= L.light_brier) return "light";
    return "normal";
  }

  // When the gate steps back for a light record, it still asks for a view at most once in this long.
  const lightGapMs = () => L.light_gap_s * 1000;

  // Same keys and meaning as ledger.stats() in Python.
  function stats(events) {
    const rs = records(events);
    const compared = rs.filter((r) => typeof r.agrees === "boolean");
    const disagreed = compared.filter((r) => !r.agrees && "winner" in r);
    const finals = compared.filter((r) => !r.agrees && "final" in r);
    const [brierScore, brierN] = brier(rs);
    return {
      decisions: rs.length,
      compared_with_ai: compared.length,
      independently_judged: count(compared, (r) => INDEPENDENT.includes(r.judged_by)),
      agreed_with_ai_pct: pct(count(compared, (r) => r.agrees), compared.length),
      resolved_disagreements: disagreed.length,
      you_right_when_disagreeing_pct: pct(count(disagreed, (r) => r.winner === "me"), disagreed.length),
      finals_after_disagreeing: finals.length,
      switched_after_disagreeing_pct: pct(count(finals, (r) => r.final === "switched"), finals.length),
      partway_after_disagreeing_pct: pct(count(finals, (r) => r.final === "partway"), finals.length),
      skipped: count(events, (e) => isEvent(e) && e.event === "skip"),
      brier: brierScore,
      brier_n: brierN,
      calibration: calibration(rs),
      drills: drillStats(events),
      unresolved: rs.filter((r) => !("winner" in r)).map((r) => r.id),
    };
  }

  function toJsonl(events) {
    return events.filter(isEvent).map((e) => JSON.stringify(e)).join("\n") + "\n";
  }

  async function loadEvents() {
    const got = await root.chrome.storage.local.get(EVENTS_KEY);
    return Array.isArray(got[EVENTS_KEY]) ? got[EVENTS_KEY].filter(isEvent) : [];
  }

  // shortcut: read-modify-write without a lock. The page and the popup rarely write in the same instant.
  async function append(event) {
    const events = await loadEvents();
    events.push(event);
    await root.chrome.storage.local.set({ [EVENTS_KEY]: events.slice(-MAX_EVENTS) });
  }

  async function isEnabled() {
    const got = await root.chrome.storage.local.get(ENABLED_KEY);
    return got[ENABLED_KEY] !== false;
  }

  async function setEnabled(on) {
    await root.chrome.storage.local.set({ [ENABLED_KEY]: Boolean(on) });
  }

  const api = { isJudgementCall, isReviewRequest, isWeakTake, commitEvent, aiEvent, finalEvent, resolveEvent, skipEvent,
    records, stats, gateLevel, lightGapMs, toJsonl, loadEvents, append, isEnabled, setEnabled, ENABLED_KEY, EVENTS_KEY,
    REVIEW_MARKER: R.review_marker, WINNERS };
  root.JG = api;
  if (typeof module !== "undefined") module.exports = api;
})(globalThis);
