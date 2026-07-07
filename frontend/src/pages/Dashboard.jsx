// NOT BUILT LOCALLY - see frontend/README.md
// KPI view for agents/admins (whole portal) and clients (their organization).
import { useEffect, useState } from "react";
import { useSession } from "../App.jsx";
import { api } from "../lib/api.js";
import { statusLabel } from "../lib/workflow.js";

function Kpi({ label, value, hint }) {
  return <div className="card kpi"><span className="muted small">{label}</span><strong>{value ?? "-"}</strong>{hint && <span className="small">{hint}</span>}</div>;
}

const pct = (x) => (x === null || x === undefined ? "-" : `${Math.round(x * 100)}%`);

export default function Dashboard() {
  const { session } = useSession();
  const role = session.user.role;
  const [data, setData] = useState(null);
  useEffect(() => { api.summary().then(setData); }, []);
  if (!data) return <p className="muted pad">Loading...</p>;
  const maxWeek = Math.max(1, ...data.weekly.map((w) => Math.max(w.created, w.resolved)));

  return (
    <section>
      <h1>{role === "client" ? `${session.organization.name} overview` : "Operations dashboard"}</h1>
      <div className="grid">
        <Kpi label="Tickets" value={data.total} />
        <Kpi label="First response SLA met" value={pct(data.sla.response.met_rate)} />
        <Kpi label="Resolution SLA met" value={pct(data.sla.resolution.met_rate)} />
        <Kpi label="Median first response" value={data.median_first_response_hours !== null ? `${data.median_first_response_hours} h` : "-"} />
        {role !== "client" && <Kpi label="Unassigned open" value={data.unassigned_open} />}
      </div>
      <div className="grid two">
        <div className="card">
          <h2>By status</h2>
          <ul className="bars">
            {Object.entries(data.by_status).map(([s, n]) => (
              <li key={s}><span>{statusLabel(s, role)}</span><span className="bar" style={{ width: `${(n / data.total) * 100}%` }} />{n}</li>
            ))}
          </ul>
        </div>
        <div className="card">
          <h2>Last 8 weeks</h2>
          <svg viewBox="0 0 320 120" className="chart" role="img" aria-label="Created and resolved per week">
            {data.weekly.map((w, i) => (
              <g key={w.week} transform={`translate(${i * 40 + 6},0)`}>
                <rect y={110 - (w.created / maxWeek) * 100} width="12" height={(w.created / maxWeek) * 100} className="created" />
                <rect x="14" y={110 - (w.resolved / maxWeek) * 100} width="12" height={(w.resolved / maxWeek) * 100} className="resolved" />
              </g>
            ))}
          </svg>
          <p className="small muted">Created (dark) and resolved (light) per week</p>
        </div>
      </div>
      {data.agents && (
        <div className="card">
          <h2>Agent workload</h2>
          <table className="table">
            <thead><tr><th>Agent</th><th>Open assigned</th><th>Resolved or closed</th></tr></thead>
            <tbody>{data.agents.map((a) => <tr key={a.id}><td>{a.name}</td><td>{a.open_assigned || 0}</td><td>{a.done || 0}</td></tr>)}</tbody>
          </table>
        </div>
      )}
    </section>
  );
}
