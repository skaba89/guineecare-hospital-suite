"""Isolated CI only: call the actual payment handler with concurrent DB sessions."""
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

from fastapi import HTTPException
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.tenant import apply_tenant_context_after_begin, bind_tenant_context
# Register the application models (including transitive foreign-key targets)
# without invoking init_db or creating tables under the restricted role.
import app.db.init_db  # noqa: F401
from app.db.base import Base
from app.modules.billing.models import Invoice, Payment
from app.modules.billing.routes import create_payment
from app.modules.billing.schemas import PaymentCreate
from app.modules.facilities.models import Facility
from app.modules.patients.models import Patient
from app.modules.users.models import User

def main():
    # Resolve all foreign keys used by the fixture before opening transactions.
    for name in ("invoices", "admissions", "departments", "payments", "users", "patients"):
        for key in Base.metadata.tables[name].foreign_keys:
            assert key.column is not None
    owner = create_engine(os.environ["DATABASE_URL"])
    app = create_engine(os.environ["APP_DATABASE_URL"], pool_size=4, max_overflow=0)
    factory = sessionmaker(bind=app, expire_on_commit=False)
    event.listen(factory, "after_begin", apply_tenant_context_after_begin)
    try:
        with Session(owner) as db:
            db.add(Facility(id="pay-ci-site", code="PAY-CI", name="Synthetic site"))
            db.flush()
            patient = Patient(facility_id="pay-ci-site", patient_number="PAY-CI-P", first_name="Synthetic", last_name="Patient")
            user = User(email="cashier@ci.example", first_name="Synthetic", last_name="Cashier",
                        role="CASHIER", facility_id="pay-ci-site", password_hash="disabled-ci-only", is_active=True)
            db.add_all([patient, user])
            db.flush()
            invoice = Invoice(facility_id="pay-ci-site", patient_id=patient.id, invoice_number="PAY-CI-INV",
                              net_amount=100, paid_amount=0, balance_due=100, status="ISSUED")
            db.add(invoice)
            db.flush()
            uid, iid = user.id, invoice.id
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
                    create_payment(iid, PaymentCreate(amount=75, payment_method="CASH"), db, user)
                    return 200
                except HTTPException as exc:
                    db.rollback()
                    return exc.status_code
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = sorted(pool.map(attempt, range(2)))
        assert outcomes == [200, 409], outcomes
        with Session(owner) as db:
            invoice = db.get(Invoice, iid)
            payments = db.query(Payment).filter(Payment.invoice_id == iid).all()
            assert len(payments) == 1
            assert payments[0].amount == 75
            assert invoice.paid_amount == 75 and invoice.balance_due == 25
            assert invoice.status == "PARTIALLY_PAID"
        result = {"outcomes": outcomes, "payments": 1, "paid_amount": 75, "balance_due": 25,
                  "scope": "direct handler, restricted PostgreSQL, two simultaneous transactions"}
        Path(__file__).with_name("postgres-payment-result.json").write_text(json.dumps(result, indent=2))
        print(json.dumps(result))
    finally:
        app.dispose()
        owner.dispose()

if __name__ == "__main__":
    main()
