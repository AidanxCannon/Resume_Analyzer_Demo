# Deployment Guide

This project ships with a Flask backend (Gunicorn) and a React frontend (Vite → Nginx). The recommended deployment flow uses the provided Docker images and `docker-compose.yml`. Below are platform-specific instructions for Render, Railway, and DigitalOcean, as well as environment configuration, Stripe setup, HTTPS guidance, and troubleshooting tips.

---

## 1. Environment Variables

Create a `.env` file in the project root (or use your platform’s secrets manager) based on `.env.example`.

| Variable | Description |
| --- | --- |
| `OPENAI_API_KEY` | API key for OpenAI completions. |
| `STRIPE_SECRET_KEY` | Stripe secret key (backend). |
| `STRIPE_WEBHOOK_SECRET` | Signing secret from Stripe webhook endpoint. |
| `FLASK_ENV` | `production` in hosted environments. |
| `FRONTEND_URL` | Public URL for the deployed frontend (`https://...`). |
| `STRIPE_SUCCESS_URL` | Stripe checkout success redirect URL (use frontend HTTPS URL). |
| `STRIPE_CANCEL_URL` | Stripe checkout cancel redirect URL. |
| `JWT_SECRET_KEY` | Secret used to sign JWT tokens. |
| `DATABASE_URL` | E.g. `sqlite:////app/data/resume_analyzer.db` or a managed DB URI. |
| `VITE_BACKEND_URL` | Public base URL of the backend used by the frontend build. |

> ❗ Keep secrets out of version control. Use platform-managed environment variables wherever possible.

---

## 2. Render Deployment

### Backend (Flask API)
1. Create a new **Web Service** from the repository.
2. Environment:
   - Runtime: Docker
   - Dockerfile: `Dockerfile`
3. Add environment variables from `.env`.
4. Set **Start Command** (Render reads `CMD` from Dockerfile automatically).
5. Enable persistent disk:
   - Add a disk mounted at `/app/data` for SQLite (recommended 1 GB+).
6. Deploy the service. Note its public URL (e.g. `https://resume-backend.onrender.com`).

### Frontend (React)
1. Create another **Web Service**.
2. Dockerfile: `Dockerfile.frontend`.
3. Set build ARG / environment variable `VITE_BACKEND_URL` to the backend URL from the previous step.
4. Deploy and verify the frontend is reachable.

---

## 3. Railway Deployment

### Backend
1. Create a **New Project** → **Deploy from GitHub**.
2. Choose the repository, configure Docker deployment.
3. Set environment variables in **Variables** tab using `.env`.
4. Attach a persistent volume (/app/data) for SQLite, or switch to Railway Postgres and update `DATABASE_URL`.
5. Deploy and grab the public domain (e.g. `https://resume-backend.up.railway.app`).

### Frontend
1. Add another service from the same repo.
2. Use `Dockerfile.frontend`.
3. Configure `VITE_BACKEND_URL` build arg/environment to point to the backend URL.
4. Deploy; Railway will emit a frontend domain.

---

## 4. DigitalOcean Deployment (App Platform)

### Backend
1. Create a **New App** and connect the repository.
2. When prompted:
   - Component type: **Web Service**.
   - Runtime: **Dockerfile** (select `Dockerfile`).
3. Configure environment variables under **Settings → Environment Variables**.
4. Add a persistent volume:
   - Mount path `/app/data`.
5. Deploy and note the backend URL.

### Frontend
1. Add another component to the app or create a separate app:
   - Runtime: Dockerfile (choose `Dockerfile.frontend`).
2. Add build argument/environment `VITE_BACKEND_URL` pointing to the backend URL.
3. Deploy; DO provides HTTPS automatically.

---

## 5. Stripe Webhook Configuration

1. In the Stripe Dashboard, go to **Developers → Webhooks**.
2. Click **Add endpoint** and set:
   - Endpoint URL: `https://<backend-domain>/stripe-webhook`.
   - Events to send: `checkout.session.completed`, `checkout.session.async_payment_succeeded`, `checkout.session.async_payment_failed`, `checkout.session.expired`.
3. Copy the **Signing secret** and set it as `STRIPE_WEBHOOK_SECRET` in your environment.

### Local Development (Optional)
Use the Stripe CLI to tunnel events:
```bash
stripe login
stripe listen --forward-to localhost:5000/stripe-webhook
```

---

## 6. Enabling HTTPS (Required for Stripe)

- **Render/Railway/DigitalOcean App Platform** automatically issue TLS certificates for their default domains.
- If using a custom domain:
  1. Add the domain in the platform dashboard.
  2. Point DNS records (CNAME / A) as instructed.
  3. Wait for certificate provisioning; Stripe requires HTTPS endpoints before accepting webhooks.

- Ensure `STRIPE_SUCCESS_URL`, `STRIPE_CANCEL_URL`, and `VITE_BACKEND_URL` use `https://` once deployed.

---

## 7. Basic Troubleshooting Commands

### Docker / Compose
```bash
# Rebuild containers
make build

# Start stack (detached)
make up

# View combined logs
docker compose logs -f

# Restart a specific service
docker compose restart backend

# Stop and remove containers
make down
```

### Kubernetes/Managed Logs
- **Render:** `render logs <service-name>`
- **Railway:** Use the service **Logs** tab or `railway logs`
- **DigitalOcean:** View logs in App Platform dashboard under **Insights → Logs**

### Database
- Inspect SQLite volume (Docker): `docker compose exec backend sqlite3 /app/data/resume_analyzer.db ".tables"`

### Stripe Webhooks
- Verify events: `stripe events list`
- Re-send an event: `stripe events resend {event_id}`

---

## 8. Deployment Checklist

- [ ] Secrets set for OpenAI, Stripe, JWT.
- [ ] Backend URL shared with frontend (`VITE_BACKEND_URL`).
- [ ] `.env` synchronized with server environment variables.
- [ ] Stripe webhook registered to the **public** HTTPS backend URL.
- [ ] TLS certificate active before running live payments.
- [ ] Database volume mounted (or managed DB configured).
- [ ] Health-check backend via `/analyze` etc. using an auth token.
- [ ] Confirm frontend static assets served over HTTPS.

Once all boxes are ticked, your Resume Analyzer should be production-ready across any of the mentioned platforms.
