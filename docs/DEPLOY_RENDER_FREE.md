# Deploy Free For Hackathon (Render)

This project can be deployed for free and shared with a public URL.

## What access is required?

You need:

1. A Render account.
2. A Git provider account (GitHub/GitLab/Bitbucket) with access to this repo.
3. Permission to authorize Render to read the repository.

No payment is required for the basic free deployment path.

## What is already configured?

A root `render.yaml` is included and defines:

1. `finops-intelligence-api` (FastAPI backend, free web service)
2. `finops-intelligence-frontend` (Next.js frontend, free web service)

The frontend uses a same-origin proxy path (`/finops-api`) and forwards to the backend URL via Render service-to-service environment variable wiring. This avoids browser-side CORS/preflight issues on restricted corporate networks.

## Deploy steps

1. Push this repository to GitHub/GitLab/Bitbucket.
2. In Render dashboard: `New` -> `Blueprint`.
3. Connect your Git provider (first time only), then select this repository.
4. Keep Blueprint path as `render.yaml`.
5. Click `Deploy Blueprint`.
6. Wait until both services are live.
7. Open `finops-intelligence-frontend` service URL and share that link.

## If you see CORS errors

1. Open the backend service in Render.
2. Confirm `FINOPS_CORS_ORIGINS` equals your frontend URL.
3. Save and redeploy backend.
4. In frontend service env, confirm:
   - `NEXT_PUBLIC_API_BASE_URL=/finops-api`
   - `FINOPS_BACKEND_URL` is linked from `finops-intelligence-api` `RENDER_EXTERNAL_URL`
5. Redeploy frontend.

## Free-tier limitations (important for demo)

1. Free web services spin down after idle time and can take around a minute to wake up.
2. Backend storage is ephemeral (`/tmp/finops.db`), so data can reset on restart/redeploy.
3. This is ideal for hackathon demos, not production.

## Demo tip before presenting

5-10 minutes before your demo, open:

1. Frontend URL
2. Backend `/healthz` URL

This warms services so the live demo feels faster.
