
import json
from pathlib import PurePosixPath
from urllib.parse import urlparse
from backend.app.services.ast_processor import ASTProcessor
from backend.app.services.repository_storage import save_repository

from backend.app.core.github_tools import get_github_tools
from backend.app.graph.state import BugSquadState
EXCLUDED_DIRECTORIES = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".next",
    "dist",
    "build",
    "target",
}

EXCLUDED_EXTENSIONS = {
    ".pyc",
    ".pyo",
    ".class",
    ".jar",
    ".exe",
    ".dll",
    ".so",
    ".o",
    ".a",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".ico",
    ".mp4",
    ".mp3",
    ".pdf",
    ".zip",
    ".tar",
    ".gz",
    ".sqlite",
    ".db",
}

LANGUAGE_MAP = {
    ".py": "Python",
    ".java": "Java",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".cpp": "C++",
    ".c": "C",
    ".h": "C/C++",
    ".hpp": "C++",
    ".cs": "C#",
    ".go": "Go",
    ".rs": "Rust",
    ".php": "PHP",
    ".rb": "Ruby",
    ".swift": "Swift",
    ".kt": "Kotlin",
    ".html": "HTML",
    ".css": "CSS",
    ".sql": "SQL",
    ".sh": "Shell",
    ".json": "JSON",
    ".yaml": "YAML",
    ".yml": "YAML",
    ".xml": "XML",
    ".md": "Markdown",
    ".txt": "Text",
}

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


def should_skip_directory(directory_path: str) -> bool:
    """Check whether a directory should be excluded."""

    directory_names = directory_path.replace("\\", "/").split("/")

    return any(
        name in EXCLUDED_DIRECTORIES
        for name in directory_names
    )


def should_skip_file(file_path: str) -> bool:
    """Check whether a file should be excluded."""

    from pathlib import PurePosixPath

    extension = PurePosixPath(file_path).suffix.lower()

    return extension in EXCLUDED_EXTENSIONS

def detect_language(file_path: str) -> str:
    """Identify language based on file extension."""

    extension = PurePosixPath(file_path).suffix.lower()

    if not extension:
        return "Unknown"

    return LANGUAGE_MAP.get(extension, "Unknown")


def extract_file_content(result):
    """Extract downloaded file content from GitHub MCP response."""

    result = normalize_result(result)

    if isinstance(result, list):
        for item in result:
            if isinstance(item, str) and not item.startswith(
                "successfully downloaded"
            ):
                return item

    if isinstance(result, dict):
        return result.get("content", "")

    if isinstance(result, str):
        return result

    raise ValueError("Unexpected file content response format.")

async def fetch_repository_files(
    github_tool,
    owner,
    repo,
    commit_sha,
):
    """
    Recursively fetch all repository files at a specific commit.
    Returns a flat list of file metadata and content.
    """

    all_files = []

    async def traverse_directory(directory_path):
        # 1. Fetch directory contents
        result = await github_tool.ainvoke({
            "owner": owner,
            "repo": repo,
            "path": directory_path,
            "sha": commit_sha,
            "fields": ["name", "type", "path", "size", "sha"],
        })

        entries = normalize_result(result)

        if not isinstance(entries, list):
            raise ValueError(
                f"Unexpected directory response: {directory_path}"
            )

        # 2. Process every directory entry
        for entry in entries:

            if not isinstance(entry, dict):
                continue

            entry_type = entry.get("type")
            file_path = entry.get("path")

            if not file_path:
                continue

            # 3. If directory, recursively traverse it
            if entry_type == "dir":

                if should_skip_directory(file_path):
                    print(f"Skipped directory: {file_path}")
                    continue

                await traverse_directory(file_path)


            elif entry_type == "file":

                if should_skip_file(file_path):
                    print(f"Skipped file: {file_path}")
                    continue

                file_result = await github_tool.ainvoke({
                    "owner": owner,
                    "repo": repo,
                    "path": file_path,
                    "sha": commit_sha,
                })

                content = extract_file_content(file_result)

                all_files.append({
                    "name": entry.get("name"),
                    "path": file_path,
                    "sha": entry.get("sha"),
                    "size": entry.get("size"),
                    "content": content,
                })

    # Start traversal from repository root
    await traverse_directory("/")

    return all_files

def prepare_repository_files(files: list) -> list:
    """Add analysis-friendly metadata to repository files."""

    prepared_files = []

    for file in files:

        file_path = file["path"]

        prepared_files.append({
            "name": file["name"],
            "path": file_path,
            "sha": file["sha"],
            "size": file["size"],
            "extension": PurePosixPath(file_path).suffix.lower(),
            "language": detect_language(file_path),
            "content": file["content"],
        })

    return prepared_files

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

        
        root_result = await tool_map["github_get_file_contents"].ainvoke({
            "owner": owner,
            "repo": repo,
            "path": "/",
            "sha": commit_sha,
            "fields": ["name", "type", "path", "size", "sha"],
        })

        print("\n========== RAW ROOT RESPONSE ==========")
        print(repr(root_result))
        print("=======================================\n")

        print("\n========== NORMALIZED ROOT RESPONSE ==========")
        print(repr(normalize_result(root_result)))
        print("==============================================\n")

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

        # 6. Recursively fetch all repository files
        files = await fetch_repository_files(
            github_tool=tool_map["github_get_file_contents"],
            owner=owner,
            repo=repo,
            commit_sha=commit_sha,
        )

        print(f"\nTotal files fetched: {len(files)}")

        for file in files:
            print(f"Fetched: {file['path']}")
            
        # 7. Prepare files for downstream analysis
        prepared_files = prepare_repository_files(files)

        print(f"\nTotal raw files fetched: {len(files)}")
        print(f"Total prepared files: {len(prepared_files)}")

        for file in prepared_files:
            print(
                f"Prepared: {file['path']} | "
                f"Language: {file['language']} | "
                f"Size: {file['size']}"
            )
        # 8. Save repository metadata
        repository_id = save_repository(
            owner=owner,
            name=repo,
            url=state["repo_url"],
        )

        # 9. Process Python files using AST Processor
        ast_processor = ASTProcessor()

        ast_results = []

        for file in prepared_files:

            if file["language"] != "Python":
                continue

            result = ast_processor.process_file(
                repository_id=repository_id,
                commit_sha=commit_sha,
                file_path=file["path"],
                blob_sha=file["sha"],
                language=file["language"],
                source_code=file["content"],
            )

            ast_results.append(result)

        print(f"\nTotal Python files processed: {len(ast_results)}")

        return {
            **state,
            "owner": owner,
            "repo": repo,
            "branches": branches,
            "latest_commit": commits,
            "commit_sha": commit_sha,
            "commit_details": commit_details,
            "files": files,
            "prepared_files": prepared_files,
            "indexing_status": "github_data_fetched",
            "errors": errors,
            "ast_records": ast_results,
        }

    except Exception as error:
        errors.append(str(error))

        return {
            **state,
            "indexing_status": "failed",
            "errors": errors,
        }
