import os
import secrets

if not os.getenv("SECRET_KEY"):
    # Generate it in the master so every worker inherits the same value.
    os.environ["SECRET_KEY"] = secrets.token_urlsafe(64)

bind = os.getenv("GUNICORN_BIND", "0.0.0.0:8000")
workers = int(os.getenv("WEB_CONCURRENCY", "4"))
worker_class = "uvicorn.workers.UvicornWorker"
