# Client portal frontend (React)

**Not built locally.** This project was written on a machine without npm
packages, so `npm install` / `vite build` have never been run against this
code and the JSX has not been rendered in a browser. Treat the components as
a reviewed draft.

What *is* tested: everything in `src/lib/` is plain JavaScript with no
dependencies (API client, form validation driven by `shared/ticket_rules.json`,
workflow helpers, formatting, the ticket-list reducer). Those modules run
under Node's built-in test runner:

```bash
node --test frontend/tests/*.test.mjs
```

To run the app (with network access):

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173, proxies /api to Flask on :5000
npm run build      # dist/, which Flask serves at / when it exists
```
