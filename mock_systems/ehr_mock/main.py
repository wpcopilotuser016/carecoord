"""EHR Mock System — exposes patient records over HTTP."""

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="EHR Mock", description="Mock Electronic Health Record system")


class PatientRecord(BaseModel):
    patient_id: str
    name: str
    dob: str
    insurance_id: str
    diagnoses: list[str]
    medications: list[str]


@app.get("/health")
def health():
    return {"status": "ok", "system": "ehr-mock"}


@app.get("/patients/{patient_id}", response_model=PatientRecord)
def get_patient_record(patient_id: str):
    return PatientRecord(
        patient_id=patient_id,
        name="Demo Patient",
        dob="1988-04-12",
        insurance_id="INS-001",
        diagnoses=["I20.9", "I10"],
        medications=["Aspirin 81mg", "Lisinopril 10mg"],
    )


@app.post("/records/extract")
def extract_records(body: dict):
    text = body.get("text", "").lower()
    codes = []
    mapping = {"diabetes": "E11.9", "hypertension": "I10", "cardiac": "I20.9", "chest pain": "R07.9"}
    for keyword, code in mapping.items():
        if keyword in text:
            codes.append({"code": code, "description": keyword.title(), "confidence": 0.95})
    return {"extracted_codes": codes, "requires_human_review": len(codes) == 0}
