// NOT BUILT LOCALLY - see frontend/README.md
// Reply box; agents can switch to an internal note and insert canned responses.
import { useState } from "react";
import rules from "../lib/rules.js";
import { validateField } from "../lib/validation.js";

export default function CommentBox({ role, canned = [], onSend }) {
  const [body, setBody] = useState("");
  const [internal, setInternal] = useState(false);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  async function send(e) {
    e.preventDefault();
    const err = validateField(rules.forms.comment.body, body);
    if (err) return setError(`Message ${err}`);
    setBusy(true);
    try {
      await onSend(body, internal);
      setBody("");
      setError(null);
    } catch (ex) {
      setError(ex.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className={`comment-box ${internal ? "comment-box--internal" : ""}`} onSubmit={send}>
      {role !== "client" && (
        <div className="row">
          <label><input type="checkbox" checked={internal} onChange={(e) => setInternal(e.target.checked)} /> Internal note</label>
          {canned.length > 0 && (
            <select value="" onChange={(e) => setBody((b) => (b ? b + "\n\n" : "") + e.target.value)} aria-label="Insert canned response">
              <option value="">Insert canned response...</option>
              {canned.map((c) => <option key={c.id} value={c.body}>{c.title}</option>)}
            </select>
          )}
        </div>
      )}
      <textarea rows={4} value={body} onChange={(e) => setBody(e.target.value)}
                placeholder={internal ? "Only agents will see this note" : "Write a reply"} aria-label="Message" />
      {error && <p className="field__error">{error}</p>}
      <button type="submit" disabled={busy}>{internal ? "Add note" : "Send reply"}</button>
    </form>
  );
}
