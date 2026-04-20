// Formatting helpers for SLA badges and timestamps.

export function relativeTime(iso, now = new Date()) {
  const diff = (new Date(iso) - now) / 1000;
  const abs = Math.abs(diff);
  const units = [["day", 86400], ["hour", 3600], ["minute", 60]];
  for (const [unit, secs] of units) {
    if (abs >= secs) {
      const n = Math.round(abs / secs);
      const label = `${n} ${unit}${n === 1 ? "" : "s"}`;
      return diff < 0 ? `${label} ago` : `in ${label}`;
    }
  }
  return "just now";
}

// sla: {state: "met"|"breached"|"paused"|"due", hours_left?}
export function slaBadge(sla) {
  switch (sla.state) {
    case "met": return { text: "Met", tone: "ok" };
    case "breached": return { text: "Breached", tone: "bad" };
    case "paused": return { text: "Paused", tone: "muted" };
    default: {
      const h = sla.hours_left;
      const text = h < 1 ? `${Math.max(0, Math.round(h * 60))} min left` : `${Math.round(h)} h left`;
      return { text, tone: h < 2 ? "warn" : "neutral" };
    }
  }
}

export const PRIORITY_TONE = { urgent: "bad", high: "warn", normal: "neutral", low: "muted" };
