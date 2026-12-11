import os

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field
from backend.agent.agent_models import Complaint, CustomerInformation, PolicyInformation

load_dotenv()

MODEL = os.getenv("GEMINI_MODEL", "google_genai:gemini-3.5-flash-lite")

SYSTEM_PROMPT = """
You verify the bank complaint message claims using only the supplied complaint, customer records,
history, and retrieved policy evidence.

Return facts supported by those inputs, unresolved claims, and the exact evidence
references supplied in the request. Do not invent references or facts.
Set policy_requires_human_review to true when a cited policy provision explicitly
requires human review. 
If the evidence is insufficient or contradictory, identify
that in unresolved_claims so the workflow can route the case to human review.
"""


class VerificationResult(BaseModel):
    requires_human_review: bool = Field(
        description="Whether the case requires human review based on the cited policy"
    )
    policy_review_reason: str | None = Field(
        description="The cited reason for mandatory policy review, if applicable"
    )
    verified_facts: list[str] | None = Field(
        description="Complaint claims supported by the supplied records and policy"
    )
    unresolved_claims: list[str] | None = Field(
        description="Missing, conflicting, or unsupported facts requiring review"
    )
    evidence_refs: list[str] = Field(
        description="Exact evidence reference identifiers supplied in the request"
    )

class VerificationRequest(BaseModel):
    complaint_information: Complaint
    customer_information: CustomerInformation
    retrieved_policy_evidence: PolicyInformation

class VerificationAgent:
    async def run_agent(self, req: VerificationRequest) -> VerificationResult:
        agent = create_agent(
            model=MODEL,
            tools=[],
            response_format=VerificationResult,
        )
        result = await agent.ainvoke(
            {
                "messages": [
                    SystemMessage(content=SYSTEM_PROMPT),
                    HumanMessage(content=req.model_dump_json()),
                ]
            }
        )
        return result["structured_response"]
