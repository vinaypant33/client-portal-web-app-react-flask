// Status labels and the actions a role may take, from the shared rules.

export const STATUS_LABELS = {
  new: "New",
  open: "Open",
  pending_client: "Waiting on you",
  resolved: "Resolved",
  closed: "Closed",
};

const AGENT_LABELS = { ...STATUS_LABELS, pending_client: "Waiting on client" };

export function statusLabel(status, role) {
  return (role === "client" ? STATUS_LABELS : AGENT_LABELS)[status] || status;
}

export function allowedTransitions(rules, status, role) {
  return Object.entries(rules.transitions[status] || {})
    .filter(([, roles]) => roles.includes(role))
    .map(([to]) => to);
}

const ACTION_LABELS = {
  open: { client: "Reopen", agent: "Start work", admin: "Start work" },
  pending_client: { agent: "Ask client", admin: "Ask client" },
  resolved: { agent: "Resolve", admin: "Resolve" },
  closed: { client: "Close ticket", agent: "Close", admin: "Close" },
};

export function actionLabel(to, role, from) {
  if (to === "open" && from === "resolved" && role !== "client") return "Reopen";
  return (ACTION_LABELS[to] && ACTION_LABELS[to][role]) || to;
}
