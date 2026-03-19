// NOT BUILT LOCALLY - see frontend/README.md
import { createContext, useContext, useEffect, useState } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { api } from "./lib/api.js";

export const SessionContext = createContext(null);
export const useSession = () => useContext(SessionContext);

export default function App() {
  const [session, setSession] = useState(undefined); // undefined = loading, null = signed out

  useEffect(() => {
    api.me().then(setSession).catch(() => setSession(null));
  }, []);

  if (session === undefined) return <p className="muted pad">Loading...</p>;

  return (
    <SessionContext.Provider value={{ session, setSession }}>
      <Routes>
        <Route path="*" element={session ? <p className="pad">Signed in as {session.user.name}</p> : <Navigate to="/login" />} />
      </Routes>
    </SessionContext.Provider>
  );
}
