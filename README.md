# OCPF Donor-Employer Map

This repo now contains a small React + FastAPI app that reads [`ocpf-2026-reports/ocpf-output.xlsx`](./ocpf-2026-reports/ocpf-output.xlsx) as its source of truth.

## Backend

Install dependencies:

```bash
python3 -m pip install -r backend/requirements.txt
```

Run the API:

```bash
uvicorn app.main:app --app-dir backend --reload
```

Useful environment variables:

- `OCPF_ENABLE_LIVE_GEOCODING=true|false`
- `OCPF_WORKBOOK_PATH=/absolute/path/to/ocpf-output.xlsx`
- `OCPF_GEOCODE_CACHE_PATH=/absolute/path/to/geocode_cache.json`
- `OCPF_NOMINATIM_USER_AGENT=your-app-contact`

## Frontend

Install dependencies:

```bash
npm install --prefix frontend
```

Run the web app:

```bash
npm run dev --prefix frontend
```

By default the frontend uses a same-origin `/api` path and Vite proxies that to `http://127.0.0.1:8000` in development, which avoids local browser CORS issues.

Set `VITE_API_BASE_URL` only if you want to point the frontend at a different backend origin.

## Tests

Backend:

```bash
python3 -m unittest discover -s backend/tests
```

Frontend:

```bash
npm test --prefix frontend
```
