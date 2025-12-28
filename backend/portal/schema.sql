-- Client portal schema (SQLite)

CREATE TABLE IF NOT EXISTS organizations (
    id         INTEGER PRIMARY KEY,
    name       TEXT NOT NULL UNIQUE,
    plan       TEXT NOT NULL DEFAULT 'standard' CHECK (plan IN ('standard', 'premium')),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS users (
    id              INTEGER PRIMARY KEY,
    email           TEXT NOT NULL UNIQUE,
    name            TEXT NOT NULL,
    role            TEXT NOT NULL CHECK (role IN ('client', 'agent', 'admin')),
    organization_id INTEGER REFERENCES organizations (id),   -- set for clients only
    password_hash   TEXT NOT NULL,
    active          INTEGER NOT NULL DEFAULT 1,
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    CHECK ((role = 'client') = (organization_id IS NOT NULL))
);

CREATE TABLE IF NOT EXISTS tickets (
    id                 INTEGER PRIMARY KEY,
    organization_id    INTEGER NOT NULL REFERENCES organizations (id),
    requester_id       INTEGER NOT NULL REFERENCES users (id),
    assignee_id        INTEGER REFERENCES users (id),
    subject            TEXT NOT NULL,
    description        TEXT NOT NULL,
    category           TEXT NOT NULL,
    priority           TEXT NOT NULL,
    status             TEXT NOT NULL DEFAULT 'new',
    created_at         TEXT NOT NULL,
    updated_at         TEXT NOT NULL,
    first_response_at  TEXT,
    resolved_at        TEXT,
    closed_at          TEXT,
    response_due_at    TEXT NOT NULL,
    resolution_due_at  TEXT NOT NULL,
    paused_since       TEXT,                      -- set while waiting on the client (SLA clock stopped)
    paused_seconds     INTEGER NOT NULL DEFAULT 0 -- total time spent waiting on the client so far
);
CREATE INDEX IF NOT EXISTS ix_tickets_org ON tickets (organization_id, status);
CREATE INDEX IF NOT EXISTS ix_tickets_assignee ON tickets (assignee_id, status);

CREATE TABLE IF NOT EXISTS comments (
    id         INTEGER PRIMARY KEY,
    ticket_id  INTEGER NOT NULL REFERENCES tickets (id),
    author_id  INTEGER NOT NULL REFERENCES users (id),
    body       TEXT NOT NULL,
    internal   INTEGER NOT NULL DEFAULT 0,          -- agent-only note, never shown to clients
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_comments_ticket ON comments (ticket_id);

CREATE TABLE IF NOT EXISTS ticket_events (
    id         INTEGER PRIMARY KEY,
    ticket_id  INTEGER NOT NULL REFERENCES tickets (id),
    actor_id   INTEGER REFERENCES users (id),
    kind       TEXT NOT NULL,                      -- created, status, assigned, priority
    old_value  TEXT,
    new_value  TEXT,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_events_ticket ON ticket_events (ticket_id);

CREATE TABLE IF NOT EXISTS login_failures (
    email      TEXT NOT NULL,
    failed_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_login_failures ON login_failures (email, failed_at);

CREATE TABLE IF NOT EXISTS notifications (
    id         INTEGER PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users (id),
    ticket_id  INTEGER NOT NULL REFERENCES tickets (id),
    kind       TEXT NOT NULL,                     -- reply, status, assigned, client_reply
    message    TEXT NOT NULL,
    created_at TEXT NOT NULL,
    read_at    TEXT
);
CREATE INDEX IF NOT EXISTS ix_notifications_user ON notifications (user_id, read_at);

CREATE TABLE IF NOT EXISTS canned_responses (
    id         INTEGER PRIMARY KEY,
    title      TEXT NOT NULL UNIQUE,
    body       TEXT NOT NULL,
    created_by INTEGER REFERENCES users (id),
    created_at TEXT NOT NULL
);
