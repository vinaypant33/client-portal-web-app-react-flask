// NOT BUILT LOCALLY - see frontend/README.md
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useSession } from "../App.jsx";
import { PriorityBadge, SlaBadge, StatusBadge } from "../components/Badge.jsx";
import CommentBox from "../components/CommentBox.jsx";
import { api } from "../lib/api.js";
import { relativeTime } from "../lib/format.js";
import { actionLabel } from "../lib/workflow.js";

export default function TicketDetail() {
  const { id } = useParams();
  const { session } = useSession();
  const role = session.user.role;
  const [ticket, setTicket] = useState(null);
  const [error, setError] = useState(null);
  const [canned, setCanned] = useState([]);
  const [agents, setAgents] = useState([]);

  useEffect(() => {
    api.ticket(id).then(setTicket).catch((e) => setError(e.status === 404 ? "Ticket not found." : e.message));
    if (role !== "client") api.cannedResponses().then((r) => setCanned(r.items)).catch(() => {});
    if (role === "admin") api.users().then((r) => setAgents(r.items.filter((u) => u.role !== "client" && u.active)));
  }, [id, role]);

  async function act(fn) {
    try { setTicket(await fn()); setError(null); } catch (e) { setError(e.message); }
  }

  if (error && !ticket) return <p className="alert pad">{error}</p>;
  if (!ticket) return <p className="muted pad">Loading...</p>;

  return (
    <article className="detail">
      <Link to="/tickets">&larr; All tickets</Link>
      <header>
        <h1>#{ticket.id} {ticket.subject}</h1>
        <div className="row">
          <StatusBadge status={ticket.status} role={role} />
          <PriorityBadge priority={ticket.priority} />
          <SlaBadge sla={ticket.sla.response} label="First response" />
          <SlaBadge sla={ticket.sla.resolution} label="Resolution" />
        </div>
      </header>
      {error && <p className="alert" role="alert">{error}</p>}
      <div className="row actions">
        {ticket.allowed_transitions.map((to) => (
          <button key={to} className={to === "closed" ? "secondary" : ""}
                  onClick={() => act(() => api.setStatus(ticket.id, to))}>
            {actionLabel(to, role, ticket.status)}
          </button>
        ))}
        {role !== "client" && ticket.assignee_id !== session.user.id && (
          <button className="secondary" onClick={() => act(() => api.updateTicket(ticket.id, { assignee_id: session.user.id }))}>
            Assign to me
          </button>
        )}
        {role === "admin" && (
          <select aria-label="Assign to" value={ticket.assignee_id || ""}
                  onChange={(e) => act(() => api.updateTicket(ticket.id, { assignee_id: e.target.value ? Number(e.target.value) : null }))}>
            <option value="">Unassigned</option>
            {agents.map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
          </select>
        )}
      </div>
      <section className="card"><p className="pre">{ticket.description}</p></section>
      <ol className="thread">
        {ticket.comments.map((c) => (
          <li key={c.id} className={c.internal ? "note" : c.author_role === "client" ? "from-client" : "from-agent"}>
            <strong>{c.author}</strong> <span className="muted">{relativeTime(c.created_at)}{c.internal ? " - internal note" : ""}</span>
            <p className="pre">{c.body}</p>
          </li>
        ))}
      </ol>
      {ticket.status !== "closed" && (
        <CommentBox role={role} canned={canned} onSend={(body, internal) => act(() => api.comment(ticket.id, body, internal))} />
      )}
      <details>
        <summary>History</summary>
        <ul className="small">
          {ticket.events.map((e, i) => (
            <li key={i}>{relativeTime(e.created_at)}: {e.actor || "system"} - {e.kind} {e.old_value ?? ""} &rarr; {e.new_value ?? ""}</li>
          ))}
        </ul>
      </details>
    </article>
  );
}
