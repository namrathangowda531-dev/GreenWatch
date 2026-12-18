# GreenWatch — React + Flask REST API

GreenWatch now uses a React/Vite single-page frontend and the existing Flask + SQLite backend.

## Requirements
- Python 3.10+
- Node.js 18+ (LTS recommended) and npm

## Run on Windows
1. Extract the ZIP.
2. Double-click `run_windows.bat`.
3. Wait for Python and npm dependencies to install.
4. Open the Vite URL shown in the terminal (normally http://127.0.0.1:5173).

## Run on macOS / Linux
```bash
chmod +x run_mac_linux.sh
./run_mac_linux.sh
```

## Manual startup
Terminal 1, from the project root:
```bash
python -m pip install -r requirements.txt
python -m flask --app app run --host 127.0.0.1 --port 5000
```
Terminal 2:
```bash
cd frontend
npm install
npm run dev
```
Open http://127.0.0.1:5173. Vite proxies `/api` and `/static` requests to Flask, so the browser uses same-origin session cookies during development.

## REST API
- `GET /api/health` — backend/database health
- `POST /api/auth/register` — citizen registration
- `POST /api/auth/login` — session login
- `POST /api/auth/logout` — logout
- `GET /api/auth/me` — current user
- `GET /api/zones` — park zones
- `GET /api/dashboard` — role-filtered dashboard data and admin summary
- `POST /api/complaints` — create complaint (JSON or multipart form with optional image)
- `GET /api/complaints/<id>` — complaint detail and activity log
- `PATCH /api/complaints/<id>` — admin assignment/status or worker status update
- `PATCH /api/facilities/<id>` — admin facility condition update

Authentication uses Flask's signed session cookie. The Vite proxy forwards API requests to Flask. For production deployment, serve the built React app behind the same origin as Flask, set a strong `GREENWATCH_SECRET`, enable HTTPS, and add CSRF protection and production-grade upload validation/storage.

## Demo credentials
- Admin: `admin@greenwatch.local` / `Admin@123`
- Worker: `ravi@greenwatch.local` / `Worker@123`

New citizens can register through the UI. These demo passwords must be changed before deployment.
