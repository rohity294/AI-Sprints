import os
import sys
import uuid
from datetime import datetime

from backend.agent.agent_models import CustomerInformation
from langchain.agents import create_agent
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain.messages import HumanMessage, SystemMessage
from langgraph.checkpoint.memory import InMemorySaver
from dotenv import load_dotenv

load_dotenv()

MODEL = os.getenv("GEMINI_MODEL", "google_genai:gemini-3.5-flash-lite")

GET_CUSTOMER_INFO_PROMPT = """
Retrieve the requested complaint context using read-only database tools only.
Call get_complaint_tool with the supplied complaint ID first. Use the returned
customer_id with get_customer_tool, assigned_to with get_employee_tool, and call
get_complaint_change_history_tool with the complaint ID. Call get_account_tool
only when account_id is present; otherwise return a null account. Do not call
create, update, or delete tools. Do not infer missing data. Return the retrieved
records in the structured response.
"""

READ_ONLY_TOOL_NAMES = {
    "get_complaint_tool",
    "get_customer_tool",
    "get_account_tool",
    "get_employee_tool",
    "get_complaint_change_history_tool",
}

class GetCustomerInfoAgent:
    def __init__(self) -> None:
        self.checkpointer = InMemorySaver()
        self.mcp_client = MultiServerMCPClient(
            {
                "bank-services": {
                    "transport": "stdio",
                    "command": sys.executable,
                    "args": ["-m", "backend.db_mcp_server"],
                },
            }
        )
        self.SYSTEM_PROMPT = GET_CUSTOMER_INFO_PROMPT
        self.ALLOWED_TOOL_NAMES = READ_ONLY_TOOL_NAMES

    async def run_agent(self, complaint_id: str) -> CustomerInformation:
        human_msg = HumanMessage(content=f"complaint_id: {complaint_id}")
        system_msg = SystemMessage(content=self.SYSTEM_PROMPT)

        available_tools = await self.mcp_client.get_tools()
        tools = [
            tool
            for tool in available_tools
            if any(
                tool.name == name or tool.name.endswith(f"_{name}")
                for name in self.ALLOWED_TOOL_NAMES
            )
        ]
        found_tool_names = {
            name
            for name in self.ALLOWED_TOOL_NAMES
            if any(
                tool.name == name or tool.name.endswith(f"_{name}")
                for tool in tools
            )
        }
        missing_tool_names = self.ALLOWED_TOOL_NAMES - found_tool_names
        if missing_tool_names:
            raise RuntimeError(
                "Database MCP server is missing required read-only tools: "
                + ", ".join(sorted(missing_tool_names))
            )

        agent = create_agent(
            model=MODEL,
            tools=tools,
            checkpointer=self.checkpointer,
            response_format=CustomerInformation,
        )
        result = await agent.ainvoke(
            {"messages": [system_msg, human_msg]},
            config={"configurable": {"thread_id": str(uuid.uuid4())}},
        )

        return result["structured_response"]
