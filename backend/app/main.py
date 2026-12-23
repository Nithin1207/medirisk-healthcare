from fastapi import FastAPI
from app.services.patient_service import get_patients

app = FastAPI(
    title="MediRisk API",
    description="Healthcare Patient Risk Assessment Platform",
    version="1.0.0",
)


@app.get("/patients")
def retrieve_patients():
    patients = get_patients()
    return patients