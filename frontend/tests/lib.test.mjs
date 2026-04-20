import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

import { validateField, validateForm } from "../src/lib/validation.js";
import { allowedTransitions, actionLabel, statusLabel } from "../src/lib/workflow.js";
import { relativeTime, slaBadge } from "../src/lib/format.js";
import { initialListState, ticketsReducer, toApiQuery } from "../src/lib/ticketsReducer.js";
import { createApi, ApiError, toQuery } from "../src/lib/api.js";

const rules = JSON.parse(readFileSync(new URL("../../shared/ticket_rules.json", import.meta.url)));
const parity = JSON.parse(readFileSync(new URL("../../shared/validation_parity.json", import.meta.url)));

test("validator matches the shared parity cases", () => {
  for (const c of parity.cases) {
    assert.equal(validateField(c.spec, c.value), c.error, JSON.stringify(c));
  }
});

test("ticket form errors match what the API reports", () => {
  const errors = validateForm(rules, "ticket", { subject: "Help", description: "too short", priority: "asap" });
  assert.deepEqual(errors, {
    subject: "must be at least 5 characters",
    description: "must be at least 20 characters",
    category: "is required",
    priority: "must be one of: low, normal, high, urgent",
  });
});

test("workflow helpers follow the shared transitions", () => {
  assert.deepEqual(allowedTransitions(rules, "resolved", "client"), ["open", "closed"]);
  assert.deepEqual(allowedTransitions(rules, "new", "agent"), ["open", "resolved"]);
  assert.deepEqual(allowedTransitions(rules, "closed", "admin"), []);
  assert.equal(statusLabel("pending_client", "client"), "Waiting on you");
  assert.equal(statusLabel("pending_client", "agent"), "Waiting on client");
  assert.equal(actionLabel("open", "client", "resolved"), "Reopen");
  assert.equal(actionLabel("open", "agent", "new"), "Start work");
});

test("formatting", () => {
  const now = new Date("2026-03-02T09:00:00Z");
  assert.equal(relativeTime("2026-03-02T07:00:00Z", now), "2 hours ago");
  assert.equal(relativeTime("2026-03-03T09:00:00Z", now), "in 1 day");
  assert.equal(relativeTime("2026-03-02T09:00:20Z", now), "just now");
  assert.deepEqual(slaBadge({ state: "due", hours_left: 0.5 }), { text: "30 min left", tone: "warn" });
  assert.deepEqual(slaBadge({ state: "due", hours_left: 20.2 }), { text: "20 h left", tone: "neutral" });
  assert.equal(slaBadge({ state: "breached" }).tone, "bad");
});

test("list reducer resets the page on filter and sort changes", () => {
  let s = { ...initialListState, page: 3, data: { pages: 5 } };
  s = ticketsReducer(s, { type: "toggle", name: "status", value: "open" });
  assert.equal(s.page, 1);
  assert.deepEqual(s.filters.status, ["open"]);
  s = ticketsReducer(s, { type: "toggle", name: "status", value: "open" });
  assert.deepEqual(s.filters.status, []);
  s = ticketsReducer(s, { type: "sort", column: "priority" });
  assert.equal(s.sort, "priority");
  s = ticketsReducer(s, { type: "sort", column: "priority" });
  assert.equal(s.sort, "-priority");
  s = ticketsReducer({ ...s, data: { pages: 5 } }, { type: "page", page: 9 });
  assert.equal(s.page, 5);
  assert.deepEqual(toApiQuery(s), { status: [], priority: [], q: "", assignee: "", sort: "-priority", page: 5, per_page: 20 });
  assert.equal(toQuery(toApiQuery(s)), "?sort=-priority&page=5&per_page=20");
  assert.throws(() => ticketsReducer(s, { type: "nope" }));
});

function fakeFetch(responses) {
  const calls = [];
  const fetchImpl = async (url, opts) => {
    calls.push({ url, ...opts });
    const { status = 200, body } = responses.shift();
    return {
      ok: status < 400,
      status,
      headers: { get: () => "application/json" },
      json: async () => body,
    };
  };
  return { fetchImpl, calls };
}

test("api client stores the CSRF token at login and sends it on writes", async () => {
  const { fetchImpl, calls } = fakeFetch([
    { body: { user: { id: 1 }, csrf_token: "tok-123" } },
    { status: 201, body: { id: 9 } },
    { body: { items: [] } },
  ]);
  const api = createApi({ fetchImpl });
  await api.login("ana@acme.test", "pw");
  await api.createTicket({ subject: "x" });
  await api.tickets({ status: ["open", "new"], q: "" });
  assert.equal(calls[1].headers["X-CSRF-Token"], "tok-123");
  assert.equal(calls[1].credentials, "same-origin");
  assert.equal(calls[2].headers["X-CSRF-Token"], undefined); // GET: no token
  assert.equal(calls[2].url, "/api/tickets?status=open%2Cnew");
});

test("api client turns error responses into ApiError with field messages", async () => {
  const { fetchImpl } = fakeFetch([{ status: 422, body: { error: "Please correct the highlighted fields.", fields: { subject: "is required" } } }]);
  const api = createApi({ fetchImpl });
  await assert.rejects(api.createTicket({}), (e) => e instanceof ApiError && e.status === 422 && e.fields.subject === "is required");
});
