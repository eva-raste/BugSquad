
import asyncio

from app.core.github_tools import get_github_tools


async def main():

    tools = await get_github_tools()

    required_tools = [
        "github_get_file_contents",
        "github_list_commits",
        "github_get_commit",
        "github_list_branches",
    ]

    for tool in tools:

        if tool.name not in required_tools:
            continue

        print("\n" + "=" * 60)
        print("TOOL:", tool.name)
        print("=" * 60)

        print("\nInput schema:")

        if hasattr(tool, "args_schema"):
            schema = tool.args_schema

            if hasattr(schema, "model_json_schema"):
                print(schema.model_json_schema())
            else:
                print(schema)

        print("\nAvailable arguments:")
        print(tool.args)


if __name__ == "__main__":
    asyncio.run(main())
