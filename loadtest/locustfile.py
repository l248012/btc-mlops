from locust import HttpUser, constant, task


class BitcoinForecastUser(HttpUser):
    """Generate continuous seven-day prediction requests."""

    wait_time = constant(0)

    def on_start(self):
        self.client.trust_env = False

    @task
    def predict(self):
        with self.client.post(
            "/predict",
            json={"forecast_days": 7},
            headers={"Host": "btc-forecast.local"},
            name="/predict",
            timeout=15,
            catch_response=True,
        ) as response:

            if response.status_code != 200:
                response.failure(
                    f"Unexpected HTTP status: {response.status_code}"
                )
                return

            try:
                result = response.json()

                if result.get("forecast_days") != 7:
                    response.failure("Incorrect forecast duration")
                    return

                if len(result.get("predictions", [])) != 7:
                    response.failure("Incorrect prediction count")
                    return

                response.success()

            except (ValueError, TypeError):
                response.failure("Invalid prediction response")
