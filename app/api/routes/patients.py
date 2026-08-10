"""Patient routes — CRUD operations for patient data."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, model_validator
from typing import Optional

from app.api.routes.auth import AuthContext, get_current_user
from app.services import storage

router = APIRouter(prefix="/patients", tags=["patients"])


class PatientCreate(BaseModel):
    # Support both approaches: 'name' OR 'first_name'+'last_name'
    name: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    date_of_birth: Optional[str] = None
    dob: Optional[str] = None  # Alternative field name
    address: Optional[str] = None
    insurance_id: Optional[str] = None
    mrn: Optional[str] = None  # Medical Record Number
    
    @model_validator(mode='after')
    def validate_name_fields(self):
        if not self.name and not self.first_name:
            raise ValueError("Either 'name' or 'first_name' must be provided")
        return self


class PatientOut(BaseModel):
    id: str
    name: str
    email: Optional[str]
    phone: Optional[str]
    date_of_birth: Optional[str]
    address: Optional[str]
    insurance_id: Optional[str]
    created_at: str


@router.post("", response_model=dict, status_code=201, summary="Create a new patient")
def create_patient(payload: PatientCreate, user: AuthContext = Depends(get_current_user)):
    if user.role not in ("provider", "coordinator", "admin"):
        raise HTTPException(403, "Role not authorized to create patients")
    return storage.create_patient(payload.model_dump())


@router.get("/{patient_id}", summary="Get patient details")
def get_patient(patient_id: str, user: AuthContext = Depends(get_current_user)):
    patient = storage.get_patient(patient_id)
    if not patient:
        raise HTTPException(404, "Patient not found")
    return patient


@router.get("", summary="List all patients")
def list_patients(user: AuthContext = Depends(get_current_user)):
    if user.role not in ("provider", "coordinator", "admin", "auditor"):
        raise HTTPException(403, "Role not authorized")
    return storage.list_patients()
