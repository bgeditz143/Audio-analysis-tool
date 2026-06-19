# Deployment Guide

This project has **two parts** that deploy to **two different hosts**:

| Part | Host | Why |
|---|---|---|
| Frontend (Next.js) | **Vercel** | Built for it. |
| Backend (FastAPI) | **Render / Railway / Fly.io** | Vercel serverless can't accept >4.5MB uploads, times out on 20–40s analysis, and can't run long-lived processes. A real container can. |

Deploy the **backend first** (you need its URL for the frontend).

---

## 1. Backend → Render (recommended, free tier works)

1. Push this repo to GitHub.
2. Render → **New + → Blueprint** → select the repo. It reads [`render.yaml`](render.yaml).
3. Fill the secret env vars (marked `sync:false`) in the dashboard:
   - `MONGODB_URI` — your Atlas SRV string
   - `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `S3_BUCKET`
   - `ELEVENLABS_API_KEY`, `GROQ_API_KEY`
   - `CORS_ORIGINS` — set **after** step 2 below to your Vercel URL, e.g. `https://calliq.vercel.app`
4. Deploy. Note the URL, e.g. `https://calliq-backend.onrender.com`. Check `…/health`.

> MongoDB Atlas: Network Access → allow `0.0.0.0/0` (or Render's egress IPs) so the
> container can connect.

> No-Docker alternative (Railway/Render native): start command
> `uvicorn app.main:app --host 0.0.0.0 --port $PORT` (see [`backend/Procfile`](backend/Procfile)),
> Python 3.11, install `pip install -e ./backend email-validator "bcrypt==4.0.1"`.

---

## 2. Frontend → Vercel

Install the CLI and deploy from the **frontend** folder:

```bash
npm i -g vercel
cd "D:\Audio analysis tool\frontend"
vercel login                       # opens browser — your account
vercel                             # first deploy (creates the project)
#   ? Set up and deploy? Yes
#   ? Which scope?  <your account>
#   ? Link to existing project? No
#   ? Project name? calliq
#   ? In which directory is your code? ./   (you're already in frontend)

# Add the backend URL, then redeploy to production:
vercel env add NEXT_PUBLIC_API_URL production
#   value: https://calliq-backend.onrender.com
vercel --prod
```

**Important:** the root directory must be `frontend`. With the CLI run from inside
`frontend/` that's automatic. If you instead import the repo via the Vercel
dashboard, set **Root Directory = `frontend`** in project settings.

---

## 3. Wire them together

1. Copy your Vercel production URL (e.g. `https://calliq.vercel.app`).
2. On Render, set `CORS_ORIGINS=https://calliq.vercel.app` and redeploy the backend
   (so the browser is allowed to call the API).
3. Open the Vercel URL → log in → upload a call. Done.

---

## Notes / limits
- **Eager mode** (`REDIS_URL=eager`) runs transcription + LLM inline in the request.
  Fine for low/moderate volume. For scale, run a separate Redis + Celery worker
  (set `REDIS_URL` to a real Redis URL and add a worker service:
  `celery -A app.workers.celery_app.celery worker`).
- **Secrets:** never commit `backend/.env` (already in `.gitignore`). Set all keys in
  the host dashboards. Rotate the keys that were shared during development.
- **Upload size:** controlled by `MAX_UPLOAD_MB`; ensure your host allows the body size.
