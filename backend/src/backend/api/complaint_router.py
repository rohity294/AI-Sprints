from backend.repository.db_manager import get_session
from backend.schemas.complaint_schemas import CreateComplaintRequest, UpdateComplaintRequest
from fastapi import APIRouter, Depends
from backend.service.complaint_service import ComplaintService
from sqlmodel import Session

complaint_router = APIRouter()

complaint_service = ComplaintService()

@complaint_router.get("/complaint/all")
def get_all_complaints(db: Session = Depends(get_session)):
    return complaint_service.get_all_complaints(db)

@complaint_router.patch("/complaint/update/{complaint_id}", status_code=201)
def update_complaint(request: UpdateComplaintRequest, complaint_id: str, db: Session = Depends(get_session)):
    return complaint_service.update_complaint(db, request, complaint_id)

@complaint_router.post("/complaint/create", status_code=201)
def create_complaint(request: CreateComplaintRequest, db: Session = Depends(get_session)):
    return complaint_service.create_complaint(db, request)

@complaint_router.get("/complaint/change_item/{complaint_history_id}")
def get_complaint_change_item(complaint_history_id: str, db: Session = Depends(get_session)):
    return complaint_service.get_single_complaint_change_item(db, complaint_history_id)
    

@complaint_router.get("/complaint/change_history/{complaint_id}")
def get_complaint_change_history(complaint_id: str, db: Session = Depends(get_session)):
    return complaint_service.get_complaint_change_history(db, complaint_id)

@complaint_router.get("/complaint/{complaint_id}")
def get_complaint_by_id(complaint_id: str, db: Session = Depends(get_session)):
        return complaint_service.get_complaint_by_id(db, complaint_id)
