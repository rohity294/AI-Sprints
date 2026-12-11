from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session

from backend.agent.agent_models import Complaint, ReviewerDecision
from backend.agent.investigation_supervisor import InvestigationSupervisor, ReviewNotPendingError
from backend.repository.db_manager import get_session
from backend.schemas.complaint_schemas import CreateComplaintRequest
from backend.service.complaint_service import ComplaintService

agent_router = APIRouter()
complaint_service = ComplaintService()
complaint_agent = InvestigationSupervisor()


@agent_router.post("/complaint/create/agent", status_code=status.HTTP_200_OK)
async def trigger_agent_resolution(
    request: CreateComplaintRequest,
    session: Session = Depends(get_session),
):
    complaint = complaint_service.create_complaint(session, request)
    agent_complaint = Complaint(
        complaint_id=complaint.complaint_id,
        customer_id=complaint.customer_id,
        account_id=complaint.account_id,
        complaint_category=complaint.category.value,
        complaint_message=complaint.customer_message,
        status=complaint.status,
        received_at=complaint.received_at,
        assigned_to=complaint.assigned_to,
    )
    result = await complaint_agent.run_agent(agent_complaint)
    return result["complaint_information"]


@agent_router.get("/review/{complaint_id}", status_code=status.HTTP_200_OK)
async def get_agent_complaint(
    complaint_id: str,
    session: Session = Depends(get_session),
):
    complaint_service.get_complaint_by_id(session, complaint_id)
    snapshot = await complaint_agent.get_agent_state(complaint_id)
    if not snapshot.values:
        raise HTTPException(status_code=404, detail="No agent run found for this complaint")

    interrupts = [
        {"id": item.id, "value": item.value}
        for task in snapshot.tasks
        for item in task.interrupts
    ]
    if interrupts:
        agent_status = "HUMAN_REVIEW"
    elif any(task.error for task in snapshot.tasks):
        agent_status = "FAILED"
    elif snapshot.next:
        agent_status = "IN_PROGRESS"
    else:
        agent_status = "COMPLETED"
    return {
        "complaint_id": complaint_id,
        "status": agent_status,
        "interrupts": interrupts,
        "reviewer_decision": snapshot.values.get("reviewer_decision"),
    }


@agent_router.post("/review/{complaint_id}/approval", status_code=status.HTTP_200_OK)
async def reviewer_approval(
    complaint_id: str,
    decision: ReviewerDecision,
    session: Session = Depends(get_session),
):
    complaint_service.get_complaint_by_id(session, complaint_id)
    try:
        return await complaint_agent.resume_agent(complaint_id, decision)
    except ReviewNotPendingError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
