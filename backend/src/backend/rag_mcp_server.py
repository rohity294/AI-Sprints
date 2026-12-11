from dotenv import load_dotenv

load_dotenv()

from backend.agent.rag_tools import mcp_server


def main() -> None:
    mcp_server.run(transport="stdio")


if __name__ == "__main__":
    main()
