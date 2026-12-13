
import asyncio

from app.core.github_tools import get_github_tools


async def main():

    print("\nLoading GitHub tools for LangGraph...\n")

    try:
        tools = await get_github_tools()

        print("Successfully loaded GitHub tools!")
        print(f"\nTotal selected tools: {len(tools)}")

        for tool in tools:
            print("\nTool:", tool.name)
            print("Description:", tool.description)

        print("\nAll tools are ready for LangGraph.")

    except Exception as error:
        print("\nError loading tools:", error)


if __name__ == "__main__":
    asyncio.run(main())
