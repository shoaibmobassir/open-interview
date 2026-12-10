# OpenInterview web UI

Vite + React + TypeScript. See the [root README](../README.md) for setup.

```bash
npm install
npm run dev      # http://127.0.0.1:5173, talks to the API on :8789 (override with VITE_API_BASE)
npm run build    # typecheck + production build into dist/
npm run lint     # oxlint
```

Pages live in `src/pages/`; all API calls and types are in `src/api.ts`.
