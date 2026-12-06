"""Isolated CI database read-load qualification, not an HTTP capacity test."""
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import median

import redis
from sqlalchemy import create_engine, text

from app.modules.facilities.models import Facility
from app.modules.patients.models import Patient
from sqlalchemy.orm import Session

FACILITIES = ("load-site-a", "load-site-b")
PATIENTS_PER_SITE = 250
REQUESTS = 1000
WORKERS = 50


def main():
    owner = create_engine(os.environ["DATABASE_URL"])
    app = create_engine(os.environ["APP_DATABASE_URL"], pool_size=5, max_overflow=5,
                        pool_timeout=10, pool_pre_ping=True)
    try:
        with Session(owner) as db:
            for site in FACILITIES:
                db.add(Facility(id=site, code=site.upper(), name="Synthetic load site"))
            db.flush()
            for site in FACILITIES:
                db.add_all([Patient(facility_id=site, patient_number=f"{site}-{i}",
                                    first_name="Synthetic", last_name="Patient")
                            for i in range(PATIENTS_PER_SITE)])
            db.commit()
        cache = redis.from_url(os.environ["REDIS_URL"], socket_timeout=2)
        assert cache.ping() is True
        cache.close()
        with app.connect() as conn:
            assert conn.execute(text("SELECT NOT rolsuper AND NOT rolbypassrls FROM pg_roles WHERE rolname=current_user")).scalar_one()
            assert conn.execute(text("SELECT count(*) FROM patients")).scalar_one() == 0

        def read(index):
            site = FACILITIES[index % len(FACILITIES)]
            start = time.perf_counter()
            with app.begin() as conn:
                conn.execute(text("SELECT set_config('app.current_facility_id', :site, true)"), {"site": site})
                conn.execute(text("SELECT set_config('app.is_super_admin', 'false', true)"))
                rows = conn.execute(text("SELECT facility_id, count(*) FROM patients GROUP BY facility_id")).all()
                assert rows == [(site, PATIENTS_PER_SITE)], "Tenant isolation or fixture count failure"
            return (time.perf_counter() - start) * 1000

        started = time.perf_counter()
        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            durations = sorted(pool.map(read, range(REQUESTS)))
        elapsed = time.perf_counter() - started
        report = {"requests": len(durations), "workers": WORKERS, "errors": 0,
                  "p50_ms": median(durations), "p95_ms": durations[949],
                  "p99_ms": durations[989], "elapsed_seconds": elapsed,
                  "redis_ping": True, "scope": "database reads only"}
        Path(__file__).with_name("postgres-load-result.json").write_text(json.dumps(report, indent=2))
        print(json.dumps(report, indent=2))
        assert report["p95_ms"] <= 1000, "Provisional CI database read threshold exceeded"
        with app.connect() as conn:
            assert conn.execute(text("SELECT count(*) FROM patients")).scalar_one() == 0
    finally:
        app.dispose()
        owner.dispose()


if __name__ == "__main__":
    main()
