# Deploy checklist

Do not run this until env values are filled in. HTTPS only in production.
Telegram QR login needs a secure origin. `http://STATIC_IP:5080` is fine to confirm
the files load. Use `https://platform.translateme.network` before asking contributors
to sign in.

## Client (VPS + nginx on port 5080)

Repo: `telegram-translator-unofficial`. Serve the built `dist/` folder. Do not run
`npm run dev` in production.

On the machine that builds (Node 24.15 or 26):

```sh
cd telegram-translator-unofficial
# Production env: BASE_URL=https://platform.translateme.network/
#                 TMN_API_URL=https://YOUR-API-HOST/v1
npm ci
npm run build:production
```

Copy `dist/` to the VPS, e.g. `/opt/tmn-telegram/dist`. Then:

```sh
sudo mkdir -p /opt/tmn-telegram
# rsync -a dist/ user@SERVER:/opt/tmn-telegram/dist/
sudo cp deploy/nginx-5080.conf /etc/nginx/sites-available/tmn-web
# edit root if the dist path differs
sudo ln -sf /etc/nginx/sites-available/tmn-web /etc/nginx/sites-enabled/tmn-web
sudo nginx -t && sudo systemctl reload nginx
sudo ufw allow 5080/tcp   # or the equivalent firewall rule
```

nginx already binds `0.0.0.0:5080`, so `http://STATIC_IP:5080` works. No extra
systemd unit is required; `nginx` is the service.

If nginx is not installed yet, you can serve with Node instead:

```sh
npm run build:production
npm run serve:5080
# or: sudo cp deploy/tmn-web.service /etc/systemd/system/ && sudo systemctl enable --now tmn-web
```

### Later: platform.translateme.network + Let’s Encrypt

1. DNS A record `platform.translateme.network` → the same static IP.
2. `sudo cp deploy/nginx-platform.conf /etc/nginx/sites-available/tmn-web-ssl`
3. `sudo ln -sf /etc/nginx/sites-available/tmn-web-ssl /etc/nginx/sites-enabled/`
4. `sudo certbot --nginx -d platform.translateme.network`
5. Rebuild with `BASE_URL=https://platform.translateme.network/` and redeploy `dist/`.
6. Set the API `CLIENT_ORIGIN` to `https://platform.translateme.network`.

## Client (Cloudflare Pages, alternative)

Repo: `telegram-translator-unofficial`

1. Production build command: `npm run build:production`
2. Output directory: `dist`
3. Node version: 26
4. Environment variables:
   - `TELEGRAM_API_ID`
   - `TELEGRAM_API_HASH`
   - `APP_TITLE=TranslateMe Network · Unofficial Telegram`
   - `APP_NAME=TranslateMe Network · Unofficial Telegram`
   - `BASE_URL=https://YOUR-SUBDOMAIN/`
   - `TMN_API_URL=https://YOUR-API-HOST/v1`
   - `TMN_SOURCE_URL` (public GitHub, GPL v3)
   - `TMN_PRIVACY_URL`
   - `TMN_R2_HOST` (R2 public host, no path)
5. CSP is generated in `vite.config.ts` (`buildCsp`). It allows `self`, Telegram web/websocket hosts, the TMN API origin, and the R2 host.
6. Confirm About / login footer show Source code and Privacy policy.
7. After deploy: QR login with a real Telegram account, then TMN sign-in against the live API.

## Backend (Render)

Repo: `tmn-workspace-api` (spec name: tmn-platform-api)

1. `render.yaml` is in the API repo. Create a Web Service from that Blueprint, or:
   - Runtime: Docker
   - Health check: `/health`
   - Bind: `0.0.0.0:$PORT` (Dockerfile already does this)
2. Attach a Render Postgres instance. Set `DATABASE_URL`.
3. Secrets:
   - `JWT_SECRET`
   - `CLIENT_ORIGIN` (the Cloudflare Pages origin, no trailing path)
   - `ADMIN_EMAIL` / `ADMIN_PASSWORD`
   - `R2_*` (Cloudflare R2)
   - `SMTP_*` (OTP email)
   - `VETTING_API_URL` / `VETTING_CALLBACK_SECRET`
4. `CHAT_WORKSPACE_ENABLED=true`
5. Dockerfile runs `alembic upgrade head` then uvicorn.
6. After first boot: `python scripts/seed.py` (admin user + 20 tasks) from a one-off shell, or run locally against the prod DB once.
7. Confirm `GET /health` and `GET /docs` (contributor + admin routes).
8. Open `/admin/login` and sign in with `ADMIN_EMAIL` / `ADMIN_PASSWORD`.

## Local pair

```sh
# API
cd tmn-workspace-api
docker compose up --build
python scripts/seed.py

# Client
cd telegram-translator-unofficial
npm run dev
```

Client `TMN_API_URL` defaults to `http://localhost:8000/v1`. OTP: set `OTP_DEBUG_CODE` in the API `.env` for a fixed 6-digit code in development.
