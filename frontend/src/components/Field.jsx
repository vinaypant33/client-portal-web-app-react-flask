// NOT BUILT LOCALLY - see frontend/README.md
// Labelled input with inline error and hint; used by every form.

export default function Field({ label, name, error, hint, as = "input", options, ...props }) {
  const id = `f-${name}`;
  const describedBy = error ? `${id}-error` : hint ? `${id}-hint` : undefined;
  const common = { id, name, "aria-invalid": Boolean(error), "aria-describedby": describedBy, ...props };
  return (
    <div className={`field ${error ? "field--error" : ""}`}>
      <label htmlFor={id}>{label}</label>
      {as === "select" ? (
        <select {...common}>
          <option value="">Choose...</option>
          {options.map(([value, text]) => <option key={value} value={value}>{text}</option>)}
        </select>
      ) : as === "textarea" ? (
        <textarea rows={6} {...common} />
      ) : (
        <input {...common} />
      )}
      {error ? <p className="field__error" id={`${id}-error`}>{error}</p>
             : hint ? <p className="field__hint" id={`${id}-hint`}>{hint}</p> : null}
    </div>
  );
}
