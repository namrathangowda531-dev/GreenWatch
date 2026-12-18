# GreenWatch — Bengaluru Smart Park Management

React + Vite frontend, Flask REST API and SQLite database. This is an academic demonstration prototype inspired by publicly described BBMP park-monitoring workflows; it is not an official BBMP service and is not connected to BBMP systems.

## Run (Windows)
1. Install Python 3.10+ and Node.js 18+ LTS.
2. Extract the ZIP and double-click `run_windows.bat`.
3. Open http://127.0.0.1:5173. Flask API: http://127.0.0.1:5000/api/health.

## Run (macOS/Linux)
`chmod +x run_mac_linux.sh && ./run_mac_linux.sh`

## Demo logins
Admin: admin@greenwatch.local / Admin@123
Worker: ravi@greenwatch.local / Worker@123 (other seeded workers use Worker@123)
Citizen: register from Citizen login.

## Features
- Separate Citizen (`/citizen-login`), Worker (`/worker-login`) and Admin (`/admin-login`) sign-in entry pages; API validates the selected role.
- Bengaluru sample park directory; park detail, Leaflet/OpenStreetMap map, zone markers and demo zone polygons.
- Walking track, kids play area, lawn/garden and amenities/seating zones. Zone geometry is illustrative, not official cadastral/survey data.
- Issue reporting by park and zone, photo upload API support, severity-based priority score, automatic category/worker recommendation using skills and lowest active workload, in-app worker/admin notifications.
- Public community issue board; citizens can support another citizen's issue once.
- Park health ratings: cleanliness, greenery, facilities and safety.
- Maintenance inspection log based on publicly described Hasiru Mitra activities (sweeping, watering, trimming, mowing, garbage removal, lights, borewell, gates).
- Worker task status updates and completion evidence; admin can verify as Resolved or return as Rework Required; notification inbox and facility condition data.

## REST endpoints
`GET /api/health`, `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`, `GET /api/parks`, `GET /api/parks/:id`, `GET /api/dashboard`, `POST /api/complaints`, `POST /api/complaints/:id/vote`, `PATCH /api/complaints/:id`, `POST /api/parks/:id/ratings`, `POST /api/inspections`, `GET /api/notifications`, `POST /api/notifications/:id/read`, `PATCH /api/facilities/:id`.

## Important limitations / production work
- Seeded park list is a starter catalogue, not an exhaustive BBMP parks register. Confirm exact park names, wards, coordinates, zone boundaries and amenities with BBMP/open data before real deployment.
- Map pins/zone polygons are demo approximations.
- Notifications are in-app only; email/SMS/push needs an approved provider and credentials. Auto-assignment is a transparent demo rule, not an official BBMP dispatch.
- The demo does not integrate with Hasiru Mitra, Sahaaya 2.0, BBMP staff accounts or official complaint systems. Do not present it as an official clone.
- Before public deployment: change `GREENWATCH_SECRET`, add CSRF protection, HTTPS, rate limiting, audit controls, secure upload scanning, backups, role administration and privacy/consent review.

## Reference name
The BBMP park-monitoring initiative is called **Hasiru Mitra** (also written Hasiru Mithra). The broader citizen volunteer park monitoring programme is also described in BBMP material as Udyana Mitra. GreenWatch is the name of this independent academic project.
