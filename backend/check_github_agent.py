
import asyncio
from app.agents.github_agent import github_agent


async def main():
    repo_url = input("Enter GitHub repository URL: ").strip()

    initial_state = {
        "repo_url": repo_url,
        "errors": [],
    }

    print("\nRunning GitHub Agent...\n")

    result = await github_agent(initial_state)

    print("Indexing status:", result.get("indexing_status"))
    print("Owner:", result.get("owner"))
    print("Repository:", result.get("repo"))
    print("Latest commit SHA:", result.get("commit_sha"))

    print("\nBranches:")
    print(result.get("branches"))

    print("\nLatest commit:")
    print(result.get("latest_commit"))

    print("\nCommit details:")
    print(result.get("commit_details"))

    print("\nRoot directory contents:")
    print(result.get("files"))

    if result.get("errors"):
        print("\nErrors:")
        for error in result["errors"]:
            print("-", error)


if __name__ == "__main__":
    asyncio.run(main())
