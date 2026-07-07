// NOT BUILT LOCALLY - see frontend/README.md
import { createContext, useContext, useEffect, useState } from "react";
import { Navigate, NavLink, Route, Routes, useNavigate } from "react-router-dom";
import { api } from "./lib/api.js";
import Admin from "./pages/Admin.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import Login from "./pages/Login.jsx";
import TicketDetail from "./pages/TicketDetail.jsx";
import Tickets from "./pages/Tickets.jsx";

export const SessionContext = createContext(null);
export const useSession = () => useContext(SessionContext);

function Notifications() {
  const [feed, setFeed] = useState({ items: [], unread: 0 });
  const [open, setOpen] = useState(false);
  const navigate = useNavigate();
  useEffect(() => {
    const load = () => api.notifications().then(setFeed).catch(() => {});
    load();
    const timer = setInterval(load, 30000);
    return () => clearInterval(timer);
  }, []);
  async function openItem(n) {
    setFeed(await api.markRead([n.id]));
    setOpen(false);
    navigate(`/tickets/${n.ticket_id}`);
  }
  return (
    <div className="bell">
      <button className="link" onClick={() => setOpen(!open)} aria-expanded={open}>
        Notifications {feed.unread > 0 && <span className="badge badge--bad">{feed.unread}</span>}
      </button>
      {open && (
        <ul className="dropdown">
          {feed.items.length === 0 && <li className="muted">Nothing new.</li>}
          {feed.items.map((n) => (
            <li key={n.id} className={n.read_at ? "muted" : ""}><button className="link" onClick={() => openItem(n)}>{n.message}</button></li>
          ))}
          {feed.unread > 0 && <li><button className="link small" onClick={async () => setFeed(await api.markRead("all"))}>Mark all read</button></li>}
        </ul>
      )}
    </div>
  );
}

function Layout({ children }) {
  const { session, setSession } = useSession();
  const role = session.user.role;
  return (
    <>
      <nav className="topbar">
        <strong>Client portal</strong>
        <NavLink to="/tickets">Tickets</NavLink>
        <NavLink to="/dashboard">Dashboard</NavLink>
        {role === "admin" && <NavLink to="/admin">Admin</NavLink>}
        <span className="grow" />
        <Notifications />
        <span className="muted">{session.user.name}{session.organization ? ` - ${session.organization.name}` : ""}</span>
        <button className="link" onClick={() => api.logout().then(() => setSession(null))}>Sign out</button>
      </nav>
      <main className="pad">{children}</main>
    </>
  );
}

export default function App() {
  const [session, setSession] = useState(undefined); // undefined = loading, null = signed out

  useEffect(() => {
    api.me().then(setSession).catch(() => setSession(null));
  }, []);

  if (session === undefined) return <p className="muted pad">Loading...</p>;
  const signedIn = (page) => (session ? <Layout>{page}</Layout> : <Navigate to="/login" replace />);

  return (
    <SessionContext.Provider value={{ session, setSession }}>
      <Routes>
        <Route path="/login" element={session ? <Navigate to="/tickets" replace /> : <Login />} />
        <Route path="/tickets" element={signedIn(<Tickets />)} />
        <Route path="/tickets/:id" element={signedIn(<TicketDetail />)} />
        <Route path="/dashboard" element={signedIn(<Dashboard />)} />
        <Route path="/admin" element={session?.user.role === "admin" ? signedIn(<Admin />) : <Navigate to="/tickets" replace />} />
        <Route path="*" element={<Navigate to={session ? "/tickets" : "/login"} replace />} />
      </Routes>
    </SessionContext.Provider>
  );
}
