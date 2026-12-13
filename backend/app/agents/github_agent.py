
import json
from urllib.parse import urlparse

from app.core.github_tools import get_github_tools
from app.graph.state import BugSquadState


def parse_github_url(repo_url: str) -> tuple[str, str]:
    """Extract owner and repository name from a GitHub URL."""

    parsed_url = urlparse(repo_url.strip())

    if parsed_url.scheme not in ("http", "https"):
        raise ValueError("GitHub URL must start with https://")

    if parsed_url.netloc.lower() != "github.com":
        raise ValueError("Please provide a valid github.com URL.")

    parts = parsed_url.path.strip("/").split("/")

    if len(parts) != 2 or not all(parts):
        raise ValueError(
            "Expected URL format: https://github.com/owner/repository"
        )

    owner = parts[0]
    repo = parts[1].removesuffix(".git")

    return owner, repo



def normalize_result(result):
    """Convert MCP content blocks into Python data."""

    # Handle MCP response content blocks
    if isinstance(result, list):
        normalized = []

        for item in result:
            if isinstance(item, dict) and item.get("type") == "text":
                text_content = item.get("text", "")

                try:
                    normalized.append(json.loads(text_content))
                except json.JSONDecodeError:
                    normalized.append(text_content)
            else:
                normalized.append(item)

        # Return the parsed content directly when there is one block
        if len(normalized) == 1:
            return normalized[0]

        return normalized

    # Handle ordinary JSON strings
    if isinstance(result, str):
        try:
            return json.loads(result)
        except json.JSONDecodeError:
            return result

    return result


def find_commit_sha(data):
    """Find the commit SHA in a tool response."""

    if isinstance(data, dict):
        if isinstance(data.get("sha"), str):
            return data["sha"]

        for value in data.values():
            sha = find_commit_sha(value)
            if sha:
                return sha

    elif isinstance(data, list):
        for item in data:
            sha = find_commit_sha(item)
            if sha:
                return sha

    return None


async def github_agent(state: BugSquadState) -> BugSquadState:
    """
    Fetch repository branches, latest commit and root directory.
    """

    errors = list(state.get("errors", []))

    try:
        # 1. Parse GitHub URL
        owner, repo = parse_github_url(state["repo_url"])

        # 2. Load GitHub MCP tools
        tools = await get_github_tools()

        tool_map = {
            tool.name: tool
            for tool in tools
        }

        required_tools = [
            "github_list_branches",
            "github_list_commits",
            "github_get_commit",
            "github_get_file_contents",
        ]

        for name in required_tools:
            if name not in tool_map:
                raise RuntimeError(f"Required GitHub tool missing: {name}")

        # 3. Fetch repository branches
        branches = await tool_map["github_list_branches"].ainvoke({
            "owner": owner,
            "repo": repo,
            "perPage": 100,
            "page": 1,
        })

        branches = normalize_result(branches)

        # 4. Fetch the latest commit from the default branch
        commits = await tool_map["github_list_commits"].ainvoke({
            "owner": owner,
            "repo": repo,
            "perPage": 1,
            "page": 1,
            "fields": ["sha", "commit", "html_url"],
        })

        commits = normalize_result(commits)

        print("\n========== RAW COMMIT RESPONSE ==========")
        print(repr(commits))
        print("=========================================\n")

        commit_sha = find_commit_sha(commits)

        if not commit_sha:
            raise RuntimeError(
                "Could not find the latest commit SHA in GitHub response."
            )

        # 5. Fetch latest commit details
        commit_details = await tool_map["github_get_commit"].ainvoke({
            "owner": owner,
            "repo": repo,
            "sha": commit_sha,
            "detail": "stats",
        })

        commit_details = normalize_result(commit_details)

        # 6. Fetch root directory contents
        files = await tool_map["github_get_file_contents"].ainvoke({
            "owner": owner,
            "repo": repo,
            "path": "/",
            "fields": ["name", "type", "path", "size", "sha"],
        })

        files = normalize_result(files)

        # 7. Update shared graph state
        return {
            **state,
            "owner": owner,
            "repo": repo,
            "branches": branches,
            "latest_commit": commits,
            "commit_sha": commit_sha,
            "commit_details": commit_details,
            "files": files,
            "indexing_status": "github_data_fetched",
            "errors": errors,
        }

    except Exception as error:
        errors.append(str(error))

        return {
            **state,
            "indexing_status": "failed",
            "errors": errors,
        }
