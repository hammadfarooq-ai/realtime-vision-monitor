# Realtime Vision Monitor — AI CCTV Analytics

Analytics service that connects to an NVR/camera via RTSP, runs person/vehicle detection (YOLO), and exposes counts via a REST API (SQLite or PostgreSQL).

---

## Quick start (local run)

```powershell
cd ai-cctv
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
.\run.ps1
```

Then open **http://localhost:8000/health** and **http://localhost:8000/analytics/latest**. Uses SQLite by default (no Docker required). Set `RTSP_URL` in `.env` when you have your NVR details.

---

## NVR / Camera Setup (Before Connecting)

### STEP 1 — Give the NVR a Static IP

1. Go to the NVR screen (connected monitor + mouse).
2. Open **Network Settings**.
3. Note the current IP (e.g. `192.168.1.108`).
4. Set it as **Static IP** (not DHCP).
5. Save settings.

This keeps the NVR IP fixed so the app and router can rely on it.

---

### STEP 2 — Create a “View Only” User

1. In the NVR go to **User Management**.
2. Create a new user (e.g. `analytics_user`).
3. Grant **only Live View** permission.
4. Set a strong password and save.

Do **not** use the main admin account for the analytics stream.

---

### STEP 3 — Port Forwarding (Router)

1. Log in to the store’s internet router.
2. Open **Port Forwarding** / **NAT**.
3. Add a rule:
   - **External Port:** 554  
   - **Internal IP:** `192.168.1.108` (your NVR IP)  
   - **Internal Port:** 554  
   - **Protocol:** TCP (or TCP/UDP)
4. Save and restart the router if required.

This lets your server reach the NVR over the internet.

---

### STEP 4 — Enable DDNS

1. On the NVR: **Network → DDNS**.
2. Enable **Lorex DDNS** (or another DDNS service).
3. Create a hostname, e.g. `store-name.lorexddns.net`.
4. Save.

DDNS gives you a stable hostname when the store’s public IP changes.

---

### STEP 5 — Details to Use in the App

You’ll need:

- **DDNS hostname** (e.g. `store-name.lorexddns.net`)
- **RTSP port** (usually `554`)
- **Username** (e.g. `analytics_user`)
- **Password**
- **Camera channel** (often `1`)

Example RTSP URL:

`rtsp://analytics_user:YOUR_PASSWORD@store-name.lorexddns.net:554/channel1`

(Replace channel path per your NVR; e.g. `/cam/realmonitor?channel=1&subtype=0` for some devices.)

---

### More Secure Option: VPN

Instead of port forwarding:

- Install a VPN (e.g. WireGuard or OpenVPN) at the store.
- Connect your server to the store network over the VPN.
- Use the NVR’s **local** IP (e.g. `192.168.1.108`) in the RTSP URL.

This avoids exposing port 554 to the internet.

---

## Project Setup

### 1. Virtual environment and dependencies

From the project root:

```bash
cd ai-cctv
python -m venv .venv
```

Activate the venv:

- **Windows (PowerShell):** `.\\.venv\Scripts\Activate.ps1`
- **Windows (CMD):** `.\\.venv\Scripts\activate.bat`
- **Linux/macOS:** `source .venv/bin/activate`

Then install dependencies:

```bash
pip install -r requirements.txt
```

### 2. Environment variables

Copy the example env and edit:

```bash
copy env.example .env
```

Edit `.env` and set at least:

- `DATABASE_URL` — use `sqlite:///./cctv_analytics.db` for local run without Docker; or `postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/cctv_analytics` if you run PostgreSQL locally.
- `RTSP_URL` — your NVR RTSP URL (from Step 5 above).
- `POSTGRES_PASSWORD` — only needed when using Docker for the DB.

For **Docker** (app + DB), set `DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@db:5432/cctv_analytics`.

### 3. Run with Docker (recommended)

Starts PostgreSQL and the app:

```bash
cd ai-cctv
docker compose up -d --build
```

- API: `http://localhost:8000`
- Logs: `docker compose logs -f app`

### 4. Run locally (no Docker)

With the venv activated and dependencies installed, from `ai-cctv`:

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Or run the script: `.\run.ps1`

Uses **SQLite** by default (`.env` has `DATABASE_URL=sqlite:///./cctv_analytics.db`), so no PostgreSQL is required. The RTSP stream will retry in the background; replace `RTSP_URL` in `.env` with your NVR URL when ready.

### 5. Run locally with PostgreSQL (Docker DB only)

Start only the database:

```bash
cd ai-cctv
docker compose up -d db
```

Set in `.env`: `DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/cctv_analytics`, then run uvicorn as above.

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/analytics/latest` | Latest person/vehicle counts for the configured camera |
| GET | `/analytics/count?type=person` | Total person count |
| GET | `/analytics/count?type=vehicle` | Total vehicle count |

---

## Summary

1. **NVR:** Static IP, view-only user, port 554 forwarding (or VPN), DDNS; collect hostname, port, user, password, channel.
2. **App:** Create venv in `ai-cctv`, install deps with `pip install -r requirements.txt`, configure `.env` (especially `DATABASE_URL` and `RTSP_URL`).
3. **Run:** Either `docker compose up -d --build` or start only `db` with Docker and run `uvicorn app.main:app --host 0.0.0.0 --port 8000` from the activated venv.
