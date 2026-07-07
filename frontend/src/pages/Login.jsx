// NOT BUILT LOCALLY - see frontend/README.md
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useSession } from "../App.jsx";
import Field from "../components/Field.jsx";
import { api } from "../lib/api.js";
import rules from "../lib/rules.js";
import { validateForm } from "../lib/validation.js";

export default function Login() {
  const { setSession } = useSession();
  const navigate = useNavigate();
  const [values, setValues] = useState({ email: "", password: "" });
  const [errors, setErrors] = useState({});
  const [message, setMessage] = useState(null);

  async function submit(e) {
    e.preventDefault();
    const found = validateForm(rules, "login", values);
    setErrors(found);
    if (Object.keys(found).length) return;
    try {
      setSession(await api.login(values.email, values.password));
      navigate("/tickets");
    } catch (err) {
      setMessage(err.message); // 401 wrong password, 429 locked out
    }
  }

  const change = (e) => setValues((v) => ({ ...v, [e.target.name]: e.target.value }));
  return (
    <main className="center">
      <form className="card form narrow" onSubmit={submit} noValidate>
        <h1>Client portal</h1>
        {message && <p className="alert" role="alert">{message}</p>}
        <Field label="E-mail" name="email" type="email" autoComplete="username" value={values.email}
               onChange={change} error={errors.email} />
        <Field label="Password" name="password" type="password" autoComplete="current-password"
               value={values.password} onChange={change} error={errors.password} />
        <button type="submit">Sign in</button>
      </form>
    </main>
  );
}
