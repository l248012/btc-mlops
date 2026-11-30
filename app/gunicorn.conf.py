import os


# Server configuration.
bind = f"0.0.0.0:{os.getenv('PORT', '5000')}"

# Worker configuration.
workers = int(os.getenv("GUNICORN_WORKERS", "2"))
worker_class = "sync"

# Timeout configuration.
timeout = int(os.getenv("GUNICORN_TIMEOUT", "60"))
graceful_timeout = 30

# Logging configuration.
accesslog = "-"
errorlog = "-"
loglevel = os.getenv("LOG_LEVEL", "INFO").lower()
