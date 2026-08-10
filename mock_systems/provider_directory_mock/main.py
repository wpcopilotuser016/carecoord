"""Provider Directory Mock."""

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Provider Directory Mock")

PROVIDERS = [
    {"npi": "1234567890", "name": "Dr. Maya Chen", "specialty": "Cardiology", "location": "New York, NY", "rating": 4.9, "accepting_new": True},
    {"npi": "1234567891", "name": "Dr. Amir Khan", "specialty": "Endocrinology", "location": "Chicago, IL", "rating": 4.7, "accepting_new": True},
    {"npi": "1234567892", "name": "Dr. Lisa Park", "specialty": "Pulmonology", "location": "Boston, MA", "rating": 4.8, "accepting_new": True},
    {"npi": "1234567893", "name": "Dr. Mark Singh", "specialty": "Orthopedics", "location": "New York, NY", "rating": 4.6, "accepting_new": False},
]


class SearchRequest(BaseModel):
    specialty: str = ""
    location: str = ""
    diagnosis: str = ""
    insurance: str = ""


@app.get("/health")
def health():
    return {"status": "ok", "system": "provider-directory-mock"}


@app.post("/search")
def search_providers(payload: SearchRequest):
    results = [p for p in PROVIDERS if not payload.specialty or payload.specialty.lower() in p["specialty"].lower()]
    return {"providers": results[:5], "total": len(results)}


@app.get("/providers/{npi}")
def get_provider(npi: str):
    p = next((p for p in PROVIDERS if p["npi"] == npi), None)
    if not p:
        from fastapi import HTTPException
        raise HTTPException(404, "Provider not found")
    return p
