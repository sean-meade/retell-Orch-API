# Account Status API

A minimal Flask REST API called by a Retell AI voice agent to look up account
status by phone number, email address, or account ID.

---

## Project layout

```
account-status-api/
├── app.py            # Flask app + routes
├── requirements.txt  # flask, gunicorn, python-dotenv
├── .env.example      # copy → .env for local dev
├── render.yaml       # render.com deploy config
└── README.md
```

---

## Running locally

### 1. Create a virtual environment

```bash
cd account-status-api
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

```bash
cp .env.example .env
# Edit .env and set a value for API_KEY
```

### 4. Start the development server

```bash
python app.py
```

Or use gunicorn exactly as render.com does:

```bash
gunicorn app:app
```

The API listens on `http://127.0.0.1:8000` (gunicorn) or `http://127.0.0.1:5000` (Flask dev server).

---

## Endpoints

### `GET /health`

Health check used by render.com. No auth required.

```
200 OK
{"status": "ok"}
```

### `POST /api/account/status`

Requires `Authorization: Bearer <API_KEY>` header.

**Request body**

```json
{ "user_identifier": "+15550001111" }
```

Accepted identifier formats:
- Phone number (e.g. `+15550001111`)
- Email address (e.g. `alice@example.com`)
- Account ID (e.g. `ACC-001`)

**Responses**

| Scenario     | HTTP | Body |
|--------------|------|------|
| Active        | 200  | `{"active": true, "status": "active", "message": "..."}` |
| Inactive/suspended | 200 | `{"active": false, "status": "inactive", "message": "..."}` |
| Not found    | 404  | `{"active": false, "status": "not_found", "message": "..."}` |
| Bad/missing auth | 401 | `{"error": "Unauthorized"}` |
| Missing body field | 400 | `{"error": "user_identifier is required"}` |

**Example (curl)**

```bash
curl -s -X POST http://127.0.0.1:8000/api/account/status \
  -H "Authorization: Bearer your-secret-here" \
  -H "Content-Type: application/json" \
  -d '{"user_identifier": "alice@example.com"}'
```

---

## Seeded test accounts

| Account ID | Phone          | Email               | Status    |
|------------|----------------|---------------------|-----------|
| ACC-001    | +15550001111   | alice@example.com   | active    |
| ACC-002    | +15550002222   | bob@example.com     | inactive  |
| ACC-003    | +15550003333   | carol@example.com   | active    |
| ACC-004    | +15550004444   | dave@example.com    | suspended |

---

## Deploying to render.com

1. Push this directory to a GitHub (or GitLab) repository.
2. In the Render dashboard click **New → Web Service** and connect the repo.
3. Render will detect `render.yaml` automatically and pre-fill the settings.
4. In the **Environment** tab, set `API_KEY` to a strong random secret.
5. Click **Deploy**. The `/health` endpoint is used by Render for health checks.

Render free-tier services spin down after ~15 minutes of inactivity. The first
request after a cold start may take a few seconds longer.

---

## Swapping in a real database

All database logic is isolated in three functions in `app.py`:

| Function | What to replace |
|----------|-----------------|
| `get_db()` | Open a connection to your real DB |
| `init_db()` | Run your real migrations / skip entirely |
| `lookup_account()` | Query your real DB |

Add the appropriate driver to `requirements.txt` (e.g. `psycopg2-binary` for
Postgres) and update `DATABASE` / connection strings. Nothing else needs to
change.
