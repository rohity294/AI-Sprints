from dotenv import load_dotenv
import sys
import os
from pydantic import BaseModel

from langchain.agents import create_agent
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain.messages import HumanMessage, SystemMessage
from langgraph.checkpoint.memory import InMemorySaver
from backend.agent.agent_models import PolicyInformation
import uuid

load_dotenv()


SYSTEM_PROMPT = """
You are a helpful assistant for handling bank complaints.
Your task is to answer the questions using the provided tools.
Do not include any additional formatting.
Backup any claims with factual evidence from the provided complaint request and policy documents,
otherwise state you don't have enough information.
"""

MODEL = os.getenv("GEMINI_MODEL", "google_genai:gemini-3.5-flash-lite")


class PolicyRequest(BaseModel):
    complaint_id: str
    message: str

class PolicyAgent:
    def __init__(self):
        self.checkpointer = InMemorySaver()
        self.mcp_client = MultiServerMCPClient(
            {
                "bank-rag": {
                    "transport": "stdio",
                    "command": sys.executable,
                    "args": ["-m", "backend.rag_mcp_server"],
                },
            }
        )

    async def run_agent(self, req: PolicyRequest) -> PolicyInformation:
        human_msg = HumanMessage(content=f"{req.model_dump_json()}")
        system_msg = SystemMessage(content=SYSTEM_PROMPT)

        tools = await self.mcp_client.get_tools()
        agent = create_agent(
            model=MODEL,
            tools=tools,
            checkpointer=self.checkpointer,
            response_format=PolicyInformation,
        )
        result = await agent.ainvoke(
            {"messages": [system_msg, human_msg]},
            config={"configurable": {"thread_id": str(uuid.uuid4())}},
        )

        return result["structured_response"]




