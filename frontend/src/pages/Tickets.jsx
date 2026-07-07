// NOT BUILT LOCALLY - see frontend/README.md
import { useEffect, useReducer, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useSession } from "../App.jsx";
import { PriorityBadge, SlaBadge, StatusBadge } from "../components/Badge.jsx";
import DataTable from "../components/DataTable.jsx";
import Pagination from "../components/Pagination.jsx";
import TicketForm from "../components/TicketForm.jsx";
import { api } from "../lib/api.js";
import { relativeTime } from "../lib/format.js";
import rules from "../lib/rules.js";
import { initialListState, ticketsReducer, toApiQuery } from "../lib/ticketsReducer.js";
import { statusLabel } from "../lib/workflow.js";

export default function Tickets() {
  const { session } = useSession();
  const role = session.user.role;
  const navigate = useNavigate();
  const [state, dispatch] = useReducer(ticketsReducer, initialListState);
  const [creating, setCreating] = useState(false);

  useEffect(() => {
    let cancelled = false;
    dispatch({ type: "loading" });
    const timer = setTimeout(() => {   // debounce typing in the search box
      api.tickets(toApiQuery(state))
        .then((data) => !cancelled && dispatch({ type: "loaded", data }))
        .catch((error) => !cancelled && dispatch({ type: "failed", error: error.message }));
    }, 250);
    return () => { cancelled = true; clearTimeout(timer); };
  }, [state.filters, state.sort, state.page]);

  async function create(values) {
    const ticket = await api.createTicket(values);
    navigate(`/tickets/${ticket.id}`);
  }

  const columns = [
    { key: "id", label: "#", render: (t) => `#${t.id}` },
    { key: "subject", label: "Subject" },
    ...(role !== "client" ? [{ key: "organization", label: "Client" }] : []),
    { key: "status", label: "Status", sortable: true, render: (t) => <StatusBadge status={t.status} role={role} /> },
    { key: "priority", label: "Priority", sortable: true, render: (t) => <PriorityBadge priority={t.priority} /> },
    { key: "resolution_due_at", label: "SLA", sortable: true, render: (t) => <SlaBadge sla={t.sla.resolution} label="Resolve" /> },
    ...(role !== "client" ? [{ key: "assignee", label: "Assignee", render: (t) => t.assignee || "-" }] : []),
    { key: "updated_at", label: "Updated", sortable: true, render: (t) => relativeTime(t.updated_at) },
  ];

  return (
    <section>
      <header className="row space">
        <h1>{role === "client" ? "Your tickets" : "Ticket queue"}</h1>
        {role === "client" && !creating && <button onClick={() => setCreating(true)}>New ticket</button>}
      </header>
      {creating && <TicketForm onSubmit={create} onCancel={() => setCreating(false)} />}
      <div className="filters row">
        <input type="search" placeholder="Search subject or text" value={state.filters.q}
               onChange={(e) => dispatch({ type: "filter", name: "q", value: e.target.value })} aria-label="Search" />
        {rules.statuses.map((s) => (
          <label key={s} className="chip">
            <input type="checkbox" checked={state.filters.status.includes(s)}
                   onChange={() => dispatch({ type: "toggle", name: "status", value: s })} />
            {statusLabel(s, role)}
          </label>
        ))}
        {role !== "client" && (
          <select value={state.filters.assignee} aria-label="Assignee"
                  onChange={(e) => dispatch({ type: "filter", name: "assignee", value: e.target.value })}>
            <option value="">Anyone</option>
            <option value="me">Assigned to me</option>
            <option value="none">Unassigned</option>
          </select>
        )}
      </div>
      {state.error && <p className="alert">{state.error}</p>}
      {state.data && (
        <>
          <DataTable columns={columns} rows={state.data.items} sort={state.sort}
                     onSort={(column) => dispatch({ type: "sort", column })}
                     onRowClick={(t) => navigate(`/tickets/${t.id}`)}
                     empty={state.loading ? "Loading..." : "No tickets match these filters."} />
          <Pagination page={state.data.page} pages={state.data.pages} total={state.data.total}
                      onPage={(page) => dispatch({ type: "page", page })} />
        </>
      )}
    </section>
  );
}
