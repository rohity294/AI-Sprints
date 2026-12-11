import os
from typing import Literal

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field
from backend.agent.agent_models import Complaint, CustomerInformation, PolicyInformation
from backend.agent.verification_agent import VerificationResult

load_dotenv()

MODEL = os.getenv("GEMINI_MODEL", "google_genai:gemini-3.5-flash-lite")

SYSTEM_PROMPT = """
Recommend whether the supplied bank complaint should be approved or declined.
Use only the verified facts and evidence in the request. Do not invent policy
requirements or evidence references. 
If the evidence does not support a clear recommendation, explain that in the 
rationale; the workflow will route uncertain cases to human review.
"""


class ResolutionRecommendation(BaseModel):
    recommendation: Literal["APPROVE", "DECLINE", "HUMAN_REVIEW"] = Field(
        description="Whether the customer's complaint should be approved, declined, or requires human review"
    )
    rationale: str = Field(
        description="Evidence-based explanation for the recommendation"
    )
    evidence_refs: list[str] = Field(
        description="Exact evidence reference identifiers supplied in the request"
    )
    requires_human_review: bool = Field(
        description="If a confident recommendation cannot be made or if already marked for human review, the case requires human review."
    )

class ResolutionRequest(BaseModel):
    complaint_information: Complaint
    customer_information: CustomerInformation
    retrieved_policy_evidence: PolicyInformation
    verified_facts: VerificationResult

class ResolutionAgent:
    async def run_agent(self, req: ResolutionRequest) -> ResolutionRecommendation:
        agent = create_agent(
            model=MODEL,
            tools=[],
            response_format=ResolutionRecommendation,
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
