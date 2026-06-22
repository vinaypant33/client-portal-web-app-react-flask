// NOT BUILT LOCALLY - see frontend/README.md
import { PRIORITY_TONE, slaBadge } from "../lib/format.js";
import { statusLabel } from "../lib/workflow.js";

export function Badge({ tone = "neutral", children, title }) {
  return <span className={`badge badge--${tone}`} title={title}>{children}</span>;
}

export function StatusBadge({ status, role }) {
  const tone = { new: "info", open: "neutral", pending_client: "warn", resolved: "ok", closed: "muted" }[status];
  return <Badge tone={tone}>{statusLabel(status, role)}</Badge>;
}

export function PriorityBadge({ priority }) {
  return <Badge tone={PRIORITY_TONE[priority]}>{priority}</Badge>;
}

export function SlaBadge({ sla, label }) {
  const { text, tone } = slaBadge(sla);
  return <Badge tone={tone} title={`${label} due ${new Date(sla.due_at).toLocaleString()}`}>{label}: {text}</Badge>;
}
