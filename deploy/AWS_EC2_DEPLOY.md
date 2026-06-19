# Deploy CallIQ on a single AWS EC2 instance (Ubuntu)

Both the FastAPI backend and the Next.js frontend run on the **same EC2 box**, behind
**Nginx**. MongoDB is your **Atlas** (cloud) and `REDIS_URL=eager`, so you do **not**
install Mongo or Redis on the server.

```
                 Internet
                    │  :80 / :443
                    ▼
              ┌───────────┐
              │   Nginx   │   client_max_body_size 250M
              └─────┬─────┘
        /api,/health│         │ everything else
                    ▼         ▼
        uvicorn :8000     next start :3000
        (FastAPI)         (Next.js)
                    │
                    ▼
        MongoDB Atlas · AWS S3 · ElevenLabs · Groq
```

Commands below assume **Ubuntu 22.04** and you're `root` (you have root SSH).
For Amazon Linux swap `apt` → `dnf` and package names accordingly.

---

## 0. Open the firewall (AWS Console)

In **EC2 → Security Groups → inbound rules**, allow:
| Type | Port | Source |
|---|---|---|
| SSH | 22 | your IP |
| HTTP | 80 | 0.0.0.0/0 |
| HTTPS | 443 | 0.0.0.0/0 |

Also in **MongoDB Atlas → Network Access**, add your EC2's **public IP** (or `0.0.0.0/0`
for a quick start) so the server can reach the database.

SSH in:
```bash
ssh root@YOUR_EC2_PUBLIC_IP
```

---

## 1. Install system dependencies

```bash
apt update && apt upgrade -y
apt install -y python3.11 python3.11-venv python3-pip nginx git ffmpeg curl

# Node.js 20 LTS
curl -fsSL https://deb.nodesource.com/setup_20.x | bash -
apt install -y nodejs

python3.11 --version && node --version && nginx -v
```

---

## 2. Get the code onto the server

**Option A — via GitHub (recommended):** push your repo, then:
```bash
mkdir -p /opt/calliq && cd /opt/calliq
git clone https://github.com/<you>/<repo>.git .
```

**Option B — copy from your Windows machine** (run in PowerShell *locally*, not on the server).
Skip the heavy/generated folders:
```powershell
cd "D:\Audio analysis tool"
scp -r backend deploy frontend\app frontend\components frontend\lib `
    frontend\package.json frontend\package-lock.json frontend\next.config.js `
    frontend\vercel.json frontend\tailwind.config.js frontend\postcss.config.js `
    frontend\tsconfig.json root@YOUR_EC2_PUBLIC_IP:/opt/calliq/
```
> Do **not** copy `backend/.venv`, `frontend/node_modules`, or `frontend/.next` — they're
> rebuilt on the server. Put the frontend files under `/opt/calliq/frontend/`.

Target layout on the server:
```
/opt/calliq/backend/   /opt/calliq/frontend/   /opt/calliq/deploy/
```

---

## 3. Backend setup

```bash
cd /opt/calliq/backend
python3.11 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -e . email-validator "bcrypt==4.0.1"
```

Create the production `.env` (use your real keys):
```bash
cat > /opt/calliq/backend/.env <<'EOF'
APP_ENV=production
SECRET_KEY=PUT_A_LONG_RANDOM_STRING_HERE
CORS_ORIGINS=http://YOUR_DOMAIN_OR_IP

MONGODB_URI=mongodb+srv://USER:PASS@cluster0.xxxx.mongodb.net/audio-analysis
MONGODB_DB=callai
REDIS_URL=eager

S3_ENDPOINT=
AWS_ACCESS_KEY_ID=AKIA...
AWS_SECRET_ACCESS_KEY=...
S3_BUCKET=amarastorage
S3_REGION=ap-south-1

ELEVENLABS_API_KEY=sk_...
GROQ_API_KEY=gsk_...
LLM_MODEL=llama-3.3-70b-versatile
STT_MODEL=scribe_v1

MAX_UPLOAD_MB=200
MIN_DURATION_SECONDS=20
ALLOWED_AUDIO_TYPES=mp3,wav,m4a,aac,ogg,mpeg,mpga,flac,webm
EOF
```
> `CORS_ORIGINS` = the public URL users open (e.g. `https://calliq.example.com`, or
> `http://YOUR_EC2_PUBLIC_IP` if no domain yet).

Seed users/indexes (idempotent) and smoke-test:
```bash
.venv/bin/python -m scripts.seed
.venv/bin/python -m scripts.check_conn        # expect MONGO + S3 OK
```

---

## 4. Frontend setup (build)

`NEXT_PUBLIC_API_URL` is baked into the browser bundle **at build time**, so set it
**before** building. Same origin as the site (Nginx routes `/api` to the backend):
```bash
cd /opt/calliq/frontend
echo "NEXT_PUBLIC_API_URL=http://YOUR_DOMAIN_OR_IP" > .env.production
npm install
npm run build
```
> Use `https://your-domain` once SSL is set up (step 7). If you change this value, you
> must `npm run build` again.

---

## 5. Run both as services (systemd)

```bash
cp /opt/calliq/deploy/calliq-backend.service  /etc/systemd/system/
cp /opt/calliq/deploy/calliq-frontend.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now calliq-backend calliq-frontend

systemctl status calliq-backend --no-pager
systemctl status calliq-frontend --no-pager
curl -s http://127.0.0.1:8000/health      # {"status":"ok",...}
curl -sI http://127.0.0.1:3000            # 200
```

---

## 6. Nginx reverse proxy

```bash
cp /opt/calliq/deploy/nginx-calliq.conf /etc/nginx/sites-available/calliq
# edit server_name in that file to your domain (or leave _ for IP-only access)
ln -sf /etc/nginx/sites-available/calliq /etc/nginx/sites-enabled/calliq
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl reload nginx
```
Now open **http://YOUR_EC2_PUBLIC_IP** — the login screen should load, and uploads
should analyze end-to-end.

---

## 7. (Optional but recommended) HTTPS with a domain

Point your domain's A-record to the EC2 public IP, then:
```bash
apt install -y certbot python3-certbot-nginx
certbot --nginx -d calliq.example.com        # auto-configures SSL + renewal
```
Then update both to use the https URL and rebuild the frontend:
```bash
# backend/.env  -> CORS_ORIGINS=https://calliq.example.com   (then: systemctl restart calliq-backend)
cd /opt/calliq/frontend
echo "NEXT_PUBLIC_API_URL=https://calliq.example.com" > .env.production
npm run build && systemctl restart calliq-frontend
```

---

## Updating after a code change
```bash
cd /opt/calliq && git pull          # (or scp the changed files)
# backend changed:
/opt/calliq/backend/.venv/bin/pip install -e ./backend   # only if deps changed
systemctl restart calliq-backend
# frontend changed:
cd /opt/calliq/frontend && npm install && npm run build && systemctl restart calliq-frontend
```

## Troubleshooting
| Symptom | Fix |
|---|---|
| Logs | `journalctl -u calliq-backend -f` / `journalctl -u calliq-frontend -f` |
| 413 Request Entity Too Large | raise `client_max_body_size` in nginx conf |
| 502 Bad Gateway | the upstream service is down — check `systemctl status calliq-*` |
| Upload works but analysis fails | check keys in `.env`; `journalctl -u calliq-backend` for the ElevenLabs/Groq error |
| Mongo connection timeout | add EC2 IP in Atlas Network Access |
| CORS error in browser | `CORS_ORIGINS` must equal the exact site origin; restart backend |
| Frontend calls localhost:8000 | `NEXT_PUBLIC_API_URL` wasn't set before `npm run build` — rebuild |
