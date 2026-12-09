"""Synthetic CI only: direct handler concurrency, not HTTP qualification."""
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

from fastapi import HTTPException
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker

import app.db.init_db  # noqa: F401
from app.core.tenant import apply_tenant_context_after_begin, bind_tenant_context
from app.modules.facilities.models import Facility
from app.modules.patients.models import Patient
from app.modules.users.models import User
from app.modules.pharmacy.models import PharmacyProduct, PharmacyStock, StockMovement
from app.modules.pharmacy.routes import dispense_to_patient


def main():
    owner = create_engine(os.environ["DATABASE_URL"])
    app = create_engine(os.environ["APP_DATABASE_URL"], pool_size=4, max_overflow=0)
    factory = sessionmaker(bind=app, expire_on_commit=False)
    event.listen(factory, "after_begin", apply_tenant_context_after_begin)
    try:
        with Session(owner) as db:
            db.add(Facility(id="pharm-ci", code="PHARM-CI", name="Synthetic site"))
            db.flush()
            patient = Patient(facility_id="pharm-ci", patient_number="PHARM-P", first_name="Synthetic", last_name="Patient")
            user = User(email="pharm@ci.example", first_name="Synthetic", last_name="Pharmacist",
                        role="PHARMACIST", facility_id="pharm-ci", password_hash="disabled-ci-only", is_active=True)
            product = PharmacyProduct(facility_id="pharm-ci", code="PHARM-ITEM", name="Synthetic product")
            db.add_all([patient, user, product])
            db.flush()
            stock = PharmacyStock(facility_id="pharm-ci", product_id=product.id, quantity_available=10)
            db.add(stock)
            db.flush()
            uid, pid, product_id, stock_id = user.id, patient.id, product.id, stock.id
            db.commit()
        with app.connect() as conn:
            assert conn.execute(text("SELECT NOT rolsuper AND NOT rolbypassrls FROM pg_roles WHERE rolname=current_user")).scalar_one()
        barrier = Barrier(2, timeout=15)

        def attempt(_):
            with factory() as db:
                user = db.get(User, uid)
                bind_tenant_context(db, user)
                barrier.wait()
                try:
                    dispense_to_patient({"product_id": product_id, "patient_id": pid, "quantity": 7}, db, user)
                    return 200
                except HTTPException as exc:
                    db.rollback()
                    return exc.status_code
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = sorted(pool.map(attempt, range(2)))
        assert outcomes == [200, 409], outcomes
        with Session(owner) as db:
            stock = db.get(PharmacyStock, stock_id)
            movements = db.query(StockMovement).filter(StockMovement.product_id == product_id).all()
            assert stock.quantity_available == 3
            assert len(movements) == 1
            assert movements[0].quantity == 7 and movements[0].movement_type == "OUT"
            assert movements[0].patient_id == pid
        report = {"outcomes": outcomes, "initial_stock": 10, "remaining_stock": 3, "movements": 1,
                  "scope": "direct handler, restricted PostgreSQL"}
        Path(__file__).with_name("postgres-pharmacy-result.json").write_text(json.dumps(report, indent=2))
        print(json.dumps(report))
    finally:
        app.dispose()
        owner.dispose()

if __name__ == "__main__":
    main()
