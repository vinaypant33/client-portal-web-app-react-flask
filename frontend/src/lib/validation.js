// Client-side form validation from shared/ticket_rules.json.
// Must give the same answers as backend/portal/rules.py check_field():
// tests/validation.test.mjs runs both against the same cases (see parity.json).

const EMAIL = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

export function validateField(spec, value) {
  if (value === undefined || value === null || (typeof value === "string" && value.trim() === "")) {
    return spec.required ? "is required" : null;
  }
  if (spec.type === "string") {
    if (typeof value !== "string") return "must be text";
    const v = value.trim();
    if (spec.minLength && v.length < spec.minLength) return `must be at least ${spec.minLength} characters`;
    if (spec.maxLength && v.length > spec.maxLength) return `must be at most ${spec.maxLength} characters`;
    if (spec.format === "email" && !EMAIL.test(v)) return "must be a valid e-mail address";
    value = v;
  } else if (spec.type === "integer") {
    if (typeof value !== "number" || !Number.isInteger(value)) return "must be a whole number";
  } else if (spec.type === "boolean") {
    if (typeof value !== "boolean") return "must be true or false";
  }
  if (spec.enum && !spec.enum.includes(value)) return "must be one of: " + spec.enum.join(", ");
  return null;
}

export function validateForm(rules, form, values) {
  const schema = rules.forms[form];
  const errors = {};
  for (const [name, spec] of Object.entries(schema)) {
    const err = validateField(spec, values[name]);
    if (err) errors[name] = err;
  }
  return errors;
}

export function fieldHints(rules, form, name) {
  const spec = rules.forms[form][name];
  const hints = [];
  if (spec.minLength) hints.push(`at least ${spec.minLength} characters`);
  if (spec.maxLength) hints.push(`max ${spec.maxLength}`);
  return hints.join(", ");
}
