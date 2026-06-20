from __future__ import annotations

# Vercel expects a callable named `app` at the top-level for WSGI detection.
# Import the Flask app from the project root and re-export it.
from app import app as app

# Also export as `application` for compatibility with some WSGI loaders.
application = app
