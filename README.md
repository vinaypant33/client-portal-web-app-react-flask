# Client Portal Web App (React + Flask)

A client portal for support tickets. Clients from each customer organization
open tickets, reply and close them; agents work a shared queue with internal
notes, assignment, canned responses and SLA clocks; admins manage users and
organizations. A dashboard shows volumes, SLA performance and agent workload.

**My role:** Full-Stack Developer

* **Backend:** Flask + SQLite (standard library `sqlite3`), fully tested with
  pytest and Flask's test client.
* **Frontend:** React 18 + React Router + Vite. **Not built locally:** the
  machine this was written on had no npm packages, so the JSX has never been
  bundled or rendered. The dependency-free modules in `frontend/src/lib/`
  (API client, validation, workflow helpers, formatting, list state) are
  tested with Node's built-in test runner. CI has a separate, allowed-to-fail
  job that runs `npm install && npm run build` for the first time.

## How it works

```
shared/ticket_rules.json   form rules, statuses, who may change which status, SLA hours
        |                                   |
backend/portal/rules.py            frontend/src/lib/validation.js, workflow.js
  (validates every request)          (instant form errors, only valid buttons shown)
```

The form rules and the status workflow live in one JSON file that both sides
read, so the form accepts exactly what the API accepts and the UI only offers
status changes the API will allow. `shared/validation_parity.json` holds
cases that both validators must answer identically (checked by pytest and by
`node --test`).

| Feature | Backend |
|---|---|
| Sign-in | session cookie (HttpOnly, SameSite=Lax) + CSRF token on every write; 5 failed logins lock the e-mail for 15 min; deactivated users are signed out on their next request |
| Access | clients see only their organization's tickets (another org's ticket is a 404, not a 403); internal notes never reach clients |
| Workflow | `new -> open -> pending_client -> resolved -> closed`, with role rules from the shared JSON; clients can reopen within 14 days |
| SLAs | response and resolution targets by plan (standard / premium) and priority; the resolution clock pauses while waiting on the client; first public agent reply stops the response clock |
| Automation | first agent reply opens a new ticket; a client reply to a ticket waiting on them puts it back in the queue; deactivating an agent returns their tickets to the queue |
| Notifications | replies, status changes and assignments, written in the same transaction |
| Admin | users (role/organization rules), organizations, canned responses |
| Reports | status and priority counts, SLA met rates, median response and resolution times, weekly trend, agent workload (clients get their own organization's view) |

API: 20 endpoints under `/api` (`tickets`, `tickets/<id>/comments`,
`tickets/<id>/status`, `notifications`, `reports/summary`, `admin/*`,
`canned-responses`, `auth/*`).

## Run it

```bash
python -m pytest -q                       # backend: 26 tests
node --test frontend/tests/*.test.mjs     # frontend lib: 7 tests

cd backend
python -m portal seed                     # demo orgs, users and 60 days of tickets
python -m portal run                      # API on http://127.0.0.1:5000

# with npm available (not done here):
cd frontend && npm install && npm run dev # http://localhost:5173, proxies /api to :5000
```

Demo accounts are listed in `backend/portal/seed.py` (local development only).
If `frontend/dist` exists, Flask also serves the built app at `/`.

## Layout

```
shared/                  ticket_rules.json, validation_parity.json
backend/portal/
  app.py                 factory, error handlers, SPA fallback
  auth.py                sessions, CSRF, roles, lockout
  rules.py               validation from the shared rules
  workflow.py            status transitions, SLA due dates and pausing
  tickets.py             tickets, replies, status, assignment
  notifications.py       notification feed
  admin.py               users, organizations, canned responses
  reports.py             dashboard numbers
  seed.py                demo data created through the API with a simulated clock
backend/tests/           pytest
frontend/src/lib/        api.js, validation.js, workflow.js, format.js, ticketsReducer.js (tested)
frontend/src/components/ Field, badges, DataTable, Pagination, TicketForm, CommentBox (not built)
frontend/src/pages/      Login, Tickets, TicketDetail, Dashboard, Admin (not built)
frontend/tests/          node --test
```

## Results

* Backend: 26 pytest tests pass (auth, CSRF, lockout, organization scoping,
  validation, workflow, SLA pausing, notifications, admin, reports, seed).
* Frontend logic: 7 `node --test` tests pass, including the validation parity
  cases shared with the backend.
* Demo seed (60 simulated days, 3 organizations, 3 agents): 121 tickets went
  through the real API; 117 closed, 4 still in progress. The dashboard report
  on that data: first-response SLA met for 76% of tickets, resolution SLA for
  83%, median first response 4.7 h, median resolution 26 h.

Found while testing: changing a ticket's priority recalculated its SLA due
dates from the creation time only and silently dropped the hours already
spent waiting on the client. The total paused time is now stored on the
ticket and added back.

## Next steps

- Build and run the React app (CI job) and add component tests with Vitest
- E-mail notifications and replying by e-mail
- File attachments on tickets
- Business-hours SLA calendars per organization
