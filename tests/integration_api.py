import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


BASE_URL = os.getenv(
    "API_BASE_URL",
    "http://localhost:5000",
).rstrip("/")


def run_test(
    name,
    method,
    endpoint,
    expected_status,
    body=None,
    content_type=True,
    expected_count=None,
):
    headers = {}

    if content_type and method == "POST":
        headers["Content-Type"] = "application/json"

    data = body.encode() if body is not None else None

    request = Request(
        BASE_URL + endpoint,
        data=data,
        headers=headers,
        method=method,
    )

    try:
        with urlopen(request, timeout=10) as response:
            status = response.status
            result = json.loads(response.read())

    except HTTPError as error:
        status = error.code
        result = json.loads(error.read())

    except (URLError, TimeoutError) as error:
        print(f"[FAIL] {name}: {error}")
        return False

    success = status == expected_status

    if expected_count is not None:
        success = success and (
            len(result.get("predictions", []))
            == expected_count
        )

    label = "PASS" if success else "FAIL"

    print(
        f"[{label}] {name:35} "
        f"Expected: {expected_status} | Actual: {status}"
    )

    if not success:
        print(f"Response: {result}")

    return success


def main():
    print("=" * 78)
    print("BITCOIN FORECASTING API - INTEGRATION TESTS")
    print(f"API URL: {BASE_URL}")
    print("=" * 78)

    results = []

    # Valid requests.
    results.append(run_test(
        "Health endpoint", "GET", "/health", 200
    ))

    results.append(run_test(
        "Default forecast", "POST", "/predict",
        200, "{}", expected_count=7
    ))

    results.append(run_test(
        "Three-day forecast", "POST", "/predict",
        200, '{"forecast_days": 3}', expected_count=3
    ))

    results.append(run_test(
        "Minimum forecast duration", "POST", "/predict",
        200, '{"forecast_days": 1}', expected_count=1
    ))

    results.append(run_test(
        "Maximum forecast duration", "POST", "/predict",
        200, '{"forecast_days": 7}', expected_count=7
    ))

    results.append(run_test(
        "Metrics endpoint", "GET", "/metrics", 200
    ))

    # Invalid forecast durations.
    results.append(run_test(
        "Zero forecast days", "POST", "/predict",
        400, '{"forecast_days": 0}'
    ))

    results.append(run_test(
        "Negative forecast days", "POST", "/predict",
        400, '{"forecast_days": -1}'
    ))

    results.append(run_test(
        "Above maximum duration", "POST", "/predict",
        400, '{"forecast_days": 8}'
    ))

    results.append(run_test(
        "String forecast duration", "POST", "/predict",
        400, '{"forecast_days": "seven"}'
    ))

    results.append(run_test(
        "Decimal forecast duration", "POST", "/predict",
        400, '{"forecast_days": 2.5}'
    ))

    results.append(run_test(
        "Null forecast duration", "POST", "/predict",
        400, '{"forecast_days": null}'
    ))

    results.append(run_test(
        "Boolean forecast duration", "POST", "/predict",
        400, '{"forecast_days": true}'
    ))

    # Invalid request payloads.
    results.append(run_test(
        "Null JSON payload", "POST", "/predict",
        400, "null"
    ))

    results.append(run_test(
        "Malformed JSON", "POST", "/predict",
        400, '{"forecast_days":'
    ))

    results.append(run_test(
        "JSON array payload", "POST", "/predict",
        400, "[1, 2, 3]"
    ))

    results.append(run_test(
        "Unsupported parameter", "POST", "/predict",
        400, '{"unknown": 123}'
    ))

    results.append(run_test(
        "Missing content type", "POST", "/predict",
        400, content_type=False
    ))

    # Test summary.
    passed = sum(results)
    failed = len(results) - passed

    print("=" * 78)
    print(f"Total tests: {len(results)}")
    print(f"Passed:      {passed}")
    print(f"Failed:      {failed}")
    print("=" * 78)

    if failed == 0:
        print("ALL API INTEGRATION TESTS PASSED")
    else:
        print("SOME API INTEGRATION TESTS FAILED")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
