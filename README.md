## Running the Production API

The Flask API is served using Gunicorn with a reusable
configuration file.

```bash
gunicorn --config app/gunicorn.conf.py app.app:app
```

To run with production environment settings:

```bash
MODEL_STAGE=production \
PORT=5000 \
GUNICORN_WORKERS=2 \
LOG_LEVEL=INFO \
gunicorn --config app/gunicorn.conf.py app.app:app
```

### Environment Variables

| Variable | Default |
|---|---|
| PORT | 5000 |
| MODEL_DIR | models |
| MODEL_STAGE | development |
| LOG_LEVEL | INFO |
| GUNICORN_WORKERS | 2 |
| GUNICORN_TIMEOUT | 60 |

## API Integration Testing

Start the API server before executing integration tests.

```bash
python tests/integration_api.py
```

To test a different deployment endpoint:

```bash
API_BASE_URL=http://localhost:5000 python tests/integration_api.py
```

The integration testing script verifies 18 scenarios
covering successful requests, forecast parameter validation,
and invalid JSON payloads.