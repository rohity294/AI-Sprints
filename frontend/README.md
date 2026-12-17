# BankCRS Frontend

React (Vite) demo UI for BankCRS. In production it is built in the
multi-stage Docker image and served by FastAPI from the same Cloud Run
container at `/`, so API calls are same-origin and need no CORS.

Local development:

```bash
npm install
npm run dev
```

The Vite dev server proxies API routes to the backend on port 8000.
Access is gated by a server-side demo passcode; see
`backend/src/backend/api/auth_router.py`. The passcode is never stored
in this frontend or in Git.
