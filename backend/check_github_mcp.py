
import asyncio

from app.core.github_mcp import discover_github_tools


async def main():

    print("\nConnecting to GitHub MCP Server...\n")

    try:
        tools = await discover_github_tools()

        print("Connection successful!")
        print(f"\nTotal tools discovered: {len(tools)}")

        print("\nAvailable GitHub tools:\n")

        for tool in tools:
            print(f"Tool: {tool['name']}")
            print(f"Description: {tool['description']}")
            print("-" * 60)

    except Exception as error:
        print(f"\nMCP connection failed: {error}")


if __name__ == "__main__":
    asyncio.run(main())
