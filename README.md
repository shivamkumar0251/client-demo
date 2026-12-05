# client-demo

Application repository for AI Workforce client demo deliveries.

## Stack

- Python standard library HTTP server
- `unittest` for backend tests

## Run

Start the API locally:

```bash
python app.py
```

The server listens on `http://127.0.0.1:8000` by default.

## Health endpoint

Request:

```bash
curl http://127.0.0.1:8000/health
```

Response:

```json
{"status": "ok", "service": "client-demo"}
```

## Test

Run the backend tests:

```bash
python -m unittest discover -s tests
```
