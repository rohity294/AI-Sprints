import asyncio
from typing import TypedDict

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from backend.agent.agent_models import (
    AgentReviewStatus,
    Complaint,
    CustomerInformation,
    PolicyInformation,
    ReviewerDecision,
)
from backend.agent.get_customer_agent import GetCustomerInfoAgent
from backend.agent.policy_agent import PolicyAgent, PolicyRequest
from backend.agent.resolution_agent import (
    ResolutionAgent,
    ResolutionRecommendation,
    ResolutionRequest,
)
from backend.agent.update_complaint_agent import UpdateComplaintAgent, UpdateComplaintRequest
from backend.agent.verification_agent import VerificationAgent, VerificationRequest, VerificationResult


class InvestigationState(TypedDict):
    complaint_id: str
    complaint_information: Complaint
    policy_info: PolicyInformation
    customer_information: CustomerInformation | None
    review_status: str
    verification_result: VerificationResult | None
    resolution_result: ResolutionRecommendation | None
    reviewer_decision: ReviewerDecision | None
    log: str
    error: str | None


class ReviewNotPendingError(Exception):
    pass


class InvestigationSupervisor:
    def __init__(self) -> None:
        self.policy_agent = PolicyAgent()
        self.get_customer_info_agent = GetCustomerInfoAgent()
        self.update_complaint_agent = UpdateComplaintAgent()
        self.verification_agent = VerificationAgent()
        self.resolution_agent = ResolutionAgent()
        self.graph = self._build_graph()
        self._review_locks: dict[str, asyncio.Lock] = {}

    def _setup_state(self, complaint: Complaint) -> InvestigationState:
        return {
            "complaint_id": complaint["complaint_id"],
            "complaint_information": complaint,
            "policy_info": {
                "answer": "",
                "chunk_ids": [],
                "chunks": [],
                "distance_scores": [],
                "rerank_scores": [],
                "rerank": False,
            },
            "customer_information": None,
            "review_status": AgentReviewStatus.IN_PROGRESS,
            "verification_result": None,
            "resolution_result": None,
            "reviewer_decision": None,
            "log": "",
            "error": None,
        }

    async def _get_customer_info(self, state: InvestigationState):
        result = await self.get_customer_info_agent.run_agent(state["complaint_id"])
        return {"customer_information": result}

    async def _get_policy_info(self, state: InvestigationState):
        request = PolicyRequest(
            complaint_id=state["complaint_id"],
            message=state["complaint_information"]["complaint_message"],
        )
        return {"policy_info": await self.policy_agent.run_agent(request)}

    async def _verification_agent(self, state: InvestigationState):
        if state["customer_information"] is None:
            raise ValueError("Customer information is missing")
        request = VerificationRequest(
            complaint_information=state["complaint_information"],
            customer_information=state["customer_information"],
            retrieved_policy_evidence=state["policy_info"],
        )
        result = await self.verification_agent.run_agent(request)
        return {
            "verification_result": result,
            "review_status": (
                AgentReviewStatus.HUMAN_REVIEW
                if result.requires_human_review
                else state["review_status"]
            ),
        }

    async def _resolution_agent(self, state: InvestigationState):
        if state["customer_information"] is None:
            raise ValueError("Customer information is missing")
        if state["verification_result"] is None:
            raise ValueError("Verification result is missing")
        request = ResolutionRequest(
            complaint_information=state["complaint_information"],
            customer_information=state["customer_information"],
            retrieved_policy_evidence=state["policy_info"],
            verified_facts=state["verification_result"],
        )
        result = await self.resolution_agent.run_agent(request)
        return {
            "resolution_result": result,
            "review_status": (
                AgentReviewStatus.HUMAN_REVIEW
                if result.requires_human_review or result.recommendation == "HUMAN_REVIEW"
                else state["review_status"]
            ),
        }

    async def _update_complaint(self, state: InvestigationState):
        if state["reviewer_decision"] is None:
            raise ValueError("Reviewer decision is missing")

        resolution = state["resolution_result"]
        verification = state["verification_result"]
        reviewer_decision = state["reviewer_decision"]
        request = UpdateComplaintRequest(
            complaint_id=state["complaint_id"],
            new_status=reviewer_decision.status,
            changed_by=reviewer_decision.employee_id,
            comments=reviewer_decision.comments if reviewer_decision else None,
            agent_recommendation=resolution.recommendation if resolution else None,
            agent_resolution_rationale=resolution.rationale if resolution else None,
            evidence_refs=self._build_evidence_refs(state),
            verified_facts=verification.verified_facts if verification else None,
            unresolved_claims=verification.unresolved_claims if verification else None,
            outcome=reviewer_decision.final_outcome,
        )
        await self.update_complaint_agent.run_agent(request)
        return {}

    def _reviewer_approval(self, state: InvestigationState):
        resolution = state["resolution_result"]
        if resolution is None:
            raise ValueError("Resolution result is missing")

        raw_decision = interrupt(
            {
                "question": "What is your decision on this complaint?",
                "complaint_id": state["complaint_id"],
                "complaint_message": state["complaint_information"]["complaint_message"],
                "recommendation": resolution.recommendation,
                "rationale": resolution.rationale,
                "evidence_refs": self._build_evidence_refs(state),
            },
            response_schema=ReviewerDecision,
        )
        return {"reviewer_decision": ReviewerDecision.model_validate(raw_decision)}

    def _build_evidence_refs(self, state: InvestigationState):
        verification = state["verification_result"]
        resolution = state["resolution_result"]
        return (verification.evidence_refs if verification else []) + (
            resolution.evidence_refs if resolution else []
        )

    def _build_graph(self):
        builder = StateGraph(InvestigationState)
        
        builder.add_node("get_policy_info", self._get_policy_info)
        builder.add_node("get_customer_info", self._get_customer_info)
        builder.add_node("verification_agent", self._verification_agent)
        builder.add_node("resolution_agent", self._resolution_agent)
        builder.add_node("reviewer_approval", self._reviewer_approval)
        builder.add_node("update_complaint", self._update_complaint)

        builder.add_edge(START, "get_policy_info")
        builder.add_edge(START, "get_customer_info")
        builder.add_edge(["get_policy_info", "get_customer_info"], "verification_agent")
        builder.add_edge("verification_agent", "resolution_agent")
        builder.add_edge("resolution_agent", "reviewer_approval")
        builder.add_edge("reviewer_approval", "update_complaint")
        builder.add_edge("update_complaint", END)
        return builder.compile(checkpointer=MemorySaver())

    @staticmethod
    def _config(complaint_id: str) -> RunnableConfig:
        return {"configurable": {"thread_id": complaint_id}}

    async def run_agent(self, complaint: Complaint):
        return await self.graph.ainvoke(
            self._setup_state(complaint), config=self._config(complaint["complaint_id"])
        )

    async def get_agent_state(self, complaint_id: str):
        return await self.graph.aget_state(self._config(complaint_id))

    async def resume_agent(self, complaint_id: str, decision: ReviewerDecision):
        lock = self._review_locks.setdefault(complaint_id, asyncio.Lock())
        async with lock:
            snapshot = await self.get_agent_state(complaint_id)
            if not any(task.interrupts for task in snapshot.tasks):
                raise ReviewNotPendingError("The complaint is not awaiting a review")
            return await self.graph.ainvoke(
                Command(resume=decision.model_dump()), config=self._config(complaint_id)
            )
