// NOT BUILT LOCALLY - see frontend/README.md
// New-ticket form. Validates as you go with the shared rules, then shows any
// field errors the API still returns (the server is the final judge).
import { useState } from "react";
import rules from "../lib/rules.js";
import { fieldHints, validateField, validateForm } from "../lib/validation.js";
import Field from "./Field.jsx";

const CATEGORY_LABELS = { billing: "Billing", technical: "Technical problem", account: "Account and access",
                          feature_request: "Feature request", other: "Something else" };

export default function TicketForm({ onSubmit, onCancel }) {
  const [values, setValues] = useState({ subject: "", description: "", category: "", priority: "normal" });
  const [touched, setTouched] = useState({});
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState(null);
  const [busy, setBusy] = useState(false);
  const spec = rules.forms.ticket;

  function change(e) {
    const { name, value } = e.target;
    setValues((v) => ({ ...v, [name]: value }));
    if (touched[name]) setErrors((errs) => ({ ...errs, [name]: validateField(spec[name], value) }));
  }

  function blur(e) {
    const { name, value } = e.target;
    setTouched((t) => ({ ...t, [name]: true }));
    setErrors((errs) => ({ ...errs, [name]: validateField(spec[name], value) }));
  }

  async function submit(e) {
    e.preventDefault();
    const found = validateForm(rules, "ticket", values);
    setErrors(found);
    setTouched({ subject: true, description: true, category: true, priority: true });
    if (Object.keys(found).length) return;
    setBusy(true);
    setFormError(null);
    try {
      await onSubmit(values);
    } catch (err) {
      setErrors(err.fields || {});
      setFormError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="card form" onSubmit={submit} noValidate>
      <h2>New ticket</h2>
      {formError && <p className="alert" role="alert">{formError}</p>}
      <Field label="Subject" name="subject" value={values.subject} onChange={change} onBlur={blur}
             error={errors.subject} hint={fieldHints(rules, "ticket", "subject")} maxLength={spec.subject.maxLength} />
      <Field label="Category" name="category" as="select" value={values.category} onChange={change} onBlur={blur}
             error={errors.category} options={spec.category.enum.map((c) => [c, CATEGORY_LABELS[c] || c])} />
      <Field label="Priority" name="priority" as="select" value={values.priority} onChange={change} onBlur={blur}
             error={errors.priority} options={spec.priority.enum.map((p) => [p, p[0].toUpperCase() + p.slice(1)])} />
      <Field label="Describe the problem" name="description" as="textarea" value={values.description}
             onChange={change} onBlur={blur} error={errors.description}
             hint={`${values.description.trim().length} / ${spec.description.maxLength}`} />
      <div className="actions">
        <button type="button" className="secondary" onClick={onCancel}>Cancel</button>
        <button type="submit" disabled={busy}>{busy ? "Sending..." : "Create ticket"}</button>
      </div>
    </form>
  );
}
