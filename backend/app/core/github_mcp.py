
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app.core.config import (
    GITHUB_MCP_IMAGE,
    get_github_token,
)


def get_github_server_parameters() -> StdioServerParameters:
    """
    Configure the GitHub MCP Docker server.

    Docker runs the server as a subprocess.
    Communication happens through STDIO.
    """

    return StdioServerParameters(
        command="docker",
        args=[
            "run",
            "--rm",
            "-i",
            "-e",
            "GITHUB_PERSONAL_ACCESS_TOKEN",
            GITHUB_MCP_IMAGE,
        ],
        env={
            "GITHUB_PERSONAL_ACCESS_TOKEN": get_github_token()
        },
    )


@asynccontextmanager
async def github_mcp_session() -> AsyncIterator[ClientSession]:
    """
    Establish an MCP session with GitHub.

    The Docker process and MCP session remain alive
    for the duration of this context.
    """

    server_params = get_github_server_parameters()

    async with stdio_client(server_params) as (read, write):

        async with ClientSession(read, write) as session:

            # Initialize MCP handshake
            await session.initialize()

            yield session


async def discover_github_tools():
    """
    Discover tools exposed by the GitHub MCP server.
    """

    async with github_mcp_session() as session:

        response = await session.list_tools()

        return [
            {
                "name": tool.name,
                "description": tool.description,
                "input_schema": tool.inputSchema,
            }
            for tool in response.tools
        ]
