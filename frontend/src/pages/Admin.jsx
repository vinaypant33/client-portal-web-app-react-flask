// NOT BUILT LOCALLY - see frontend/README.md
import { useEffect, useState } from "react";
import DataTable from "../components/DataTable.jsx";
import Field from "../components/Field.jsx";
import { api } from "../lib/api.js";
import rules from "../lib/rules.js";
import { validateForm } from "../lib/validation.js";

const EMPTY = { email: "", name: "", role: "client", organization_id: "", password: "" };

export default function Admin() {
  const [users, setUsers] = useState([]);
  const [orgs, setOrgs] = useState([]);
  const [values, setValues] = useState(EMPTY);
  const [errors, setErrors] = useState({});
  const [message, setMessage] = useState(null);

  const load = () => Promise.all([api.users(), api.organizations()]).then(([u, o]) => { setUsers(u.items); setOrgs(o.items); });
  useEffect(() => { load(); }, []);

  async function create(e) {
    e.preventDefault();
    const payload = { ...values, organization_id: values.organization_id ? Number(values.organization_id) : undefined };
    const found = validateForm(rules, "user", payload);
    setErrors(found);
    if (Object.keys(found).length) return;
    try {
      await api.createUser(payload);
      setValues(EMPTY);
      setMessage("User created.");
      load();
    } catch (err) {
      setErrors(err.fields || {});
      setMessage(err.message);
    }
  }

  const change = (e) => setValues((v) => ({ ...v, [e.target.name]: e.target.value }));
  const toggle = async (u) => { await api.updateUser(u.id, { active: !u.active }); load(); };

  return (
    <section>
      <h1>Administration</h1>
      <div className="grid two">
        <form className="card form" onSubmit={create} noValidate>
          <h2>Add user</h2>
          {message && <p className="small">{message}</p>}
          <Field label="E-mail" name="email" value={values.email} onChange={change} error={errors.email} />
          <Field label="Name" name="name" value={values.name} onChange={change} error={errors.name} />
          <Field label="Role" name="role" as="select" value={values.role} onChange={change} error={errors.role}
                 options={rules.forms.user.role.enum.map((r) => [r, r])} />
          {values.role === "client" && (
            <Field label="Organization" name="organization_id" as="select" value={values.organization_id}
                   onChange={change} error={errors.organization_id} options={orgs.map((o) => [String(o.id), o.name])} />
          )}
          <Field label="Temporary password" name="password" type="password" value={values.password}
                 onChange={change} error={errors.password} hint="at least 10 characters" />
          <button type="submit">Create user</button>
        </form>
        <div className="card">
          <h2>Organizations</h2>
          <DataTable rows={orgs} columns={[{ key: "name", label: "Name" }, { key: "plan", label: "Plan" },
            { key: "users", label: "Users" }, { key: "open_tickets", label: "Open", render: (o) => o.open_tickets || 0 }]} />
        </div>
      </div>
      <div className="card">
        <h2>Users</h2>
        <DataTable rows={users} columns={[
          { key: "name", label: "Name" }, { key: "email", label: "E-mail" }, { key: "role", label: "Role" },
          { key: "organization", label: "Organization", render: (u) => u.organization || "-" },
          { key: "active", label: "", render: (u) => <button className="secondary" onClick={() => toggle(u)}>{u.active ? "Deactivate" : "Activate"}</button> },
        ]} />
      </div>
    </section>
  );
}
