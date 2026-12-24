
from langchain_mcp_adapters.client import MultiServerMCPClient

from backend.app.core.config import (
    GITHUB_MCP_IMAGE,
    get_github_token,
)


# Tools required by our initial repository workflow
REPOSITORY_TOOLS = {
    "github_get_file_contents",
    "github_list_commits",
    "github_get_commit",
    "github_list_branches",
    "github_search_repositories",
    "github_search_code",
}


def create_github_mcp_client() -> MultiServerMCPClient:
    """
    Create an MCP client configured for GitHub.

    Docker launches the GitHub MCP server.
    STDIO handles communication.
    """

    token = get_github_token()

    return MultiServerMCPClient(
        {
            "github": {
                "transport": "stdio",
                "command": "docker",
                "args": [
                    "run",
                    "--rm",
                    "-i",
                    "-e",
                    "GITHUB_PERSONAL_ACCESS_TOKEN",
                    GITHUB_MCP_IMAGE,
                ],
                "env": {
                    "GITHUB_PERSONAL_ACCESS_TOKEN": token
                },
            }
        },
        tool_name_prefix=True,
    )


async def get_github_tools():
    """
    Discover GitHub MCP tools and return
    only the tools required by our workflow.
    """

    client = create_github_mcp_client()

    all_tools = await client.get_tools()

    selected_tools = [
        tool
        for tool in all_tools
        if tool.name in REPOSITORY_TOOLS
    ]

    if not selected_tools:
        raise RuntimeError(
            "No expected GitHub tools were discovered."
        )

    return selected_tools
