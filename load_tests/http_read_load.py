"""CI-only HTTP qualification against a fresh synthetic SQLite database."""
from locust import HttpUser, between, events, task
from locust.exception import StopUser


class HospitalReadUser(HttpUser):
    wait_time = between(0.2, 0.6)

    def on_start(self):
        token = None
        with self.client.post("/api/v1/auth/login",
                              json={"email": "admin@guineecare.com", "password": "admin123"},
                              catch_response=True, name="POST /auth/login") as response:
            try:
                token = response.json().get("access_token") if response.status_code == 200 else None
            except ValueError:
                pass
            if not token:
                response.failure("Authentication did not issue an access token")
        if not token:
            raise StopUser()
        self.client.headers.update({"Authorization": f"Bearer {token}"})

    @task(4)
    def patients(self):
        with self.client.get("/api/v1/patients?page=1&page_size=20",
                             catch_response=True, name="GET /patients") as response:
            if response.status_code == 200:
                try:
                    if not isinstance(response.json()["data"], list):
                        response.failure("Unexpected patient response")
                except (ValueError, KeyError, TypeError):
                    response.failure("Invalid patient response")

    @task(2)
    def identity(self):
        self.client.get("/api/v1/auth/me", name="GET /auth/me")

    @task(1)
    def readiness(self):
        self.client.get("/health/ready", name="GET /health/ready")


@events.quitting.add_listener
def enforce_gate(environment, **kwargs):
    stats = environment.stats.total
    if stats.num_requests < 100 or stats.num_failures or stats.get_response_time_percentile(0.95) > 2000:
        environment.process_exit_code = 1
