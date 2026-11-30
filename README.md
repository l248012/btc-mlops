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

## Automated Unit Testing

The project uses Pytest for isolated Flask API unit testing.

Unit tests do not require a running API server, an internet
connection, historical data, or a trained model artifact.

Run all unit tests:

```bash
python -m pytest
```

Run the API unit testing suite:

```bash
python -m pytest tests/test_api.py -v
```

### Unit Test Coverage

The unit testing suite includes 25 test cases covering:

- Health endpoint validation.
- Default and custom forecast durations.
- Prediction response structure and dates.
- Invalid forecast parameters.
- Null and malformed JSON payloads.
- Unsupported request parameters.
- Model evaluation metrics.
- Internal server errors.
- Model availability errors.
- Invalid model prediction outputs.

Mock models and Pytest monkeypatch are used to isolate
the API logic from the actual ARIMA forecasting model.

### Testing Strategy

- Unit tests: tests/test_api.py
- Integration tests: tests/integration_api.py
- Pytest configuration: pytest.ini

Unit tests are intended for automated CI execution.
Integration tests verify a running API deployment.