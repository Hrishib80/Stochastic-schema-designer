SchemaCreator — Vercel deployment
=================================

Quick steps to deploy this Flask app to Vercel:

1. Install the dependencies locally (recommended in a virtualenv):

```bash
python -m venv .venv
source .venv/bin/activate   # or .venv\Scripts\Activate.ps1 on Windows
pip install -r requirements.txt
```

2. Log into Vercel (install `vercel` CLI) and deploy:

```bash
npm i -g vercel
vercel login
vercel --prod
```

Notes:
- The `api/index.py` file exposes the Flask `app` object so Vercel's Python builder
  can detect and serve the WSGI app.
- `requirements.txt` includes `Flask` and `gunicorn` to ensure proper runtime.
