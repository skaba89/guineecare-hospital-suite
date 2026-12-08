from datetime import datetime
from app.modules.facilities.models import Facility
from app.modules.patients.models import Patient
from app.modules.users.models import User
from app.modules.reporting.national_service import compute_national_dashboard


def test_regional_breakdown_matches_filtered_patient_total(db):
    db.add_all([Facility(id="filter-a", code="FILTER-A", name="Synthetic A", region="Region A"),
                Facility(id="filter-b", code="FILTER-B", name="Synthetic B", region="Region B")])
    db.flush()
    for i, site, year in [(1, "filter-a", 2026), (2, "filter-a", 2025), (3, "filter-b", 2026)]:
        db.add(Patient(facility_id=site, patient_number=f"FILTER-{i}", first_name="Synthetic",
                       last_name="Patient", created_at=datetime(year, 1, 15)))
    db.commit()
    user = User(role="SUPER_ADMIN")
    result = compute_national_dashboard(db, user, facility_id="filter-a", period="202601")
    assert result["facilities_count"] == 1
    assert result["indicators"]["total_patients"] == 1
    assert result["by_region"] == [{"region": "Region A", "facilities_count": 1, "patients_count": 1}]
