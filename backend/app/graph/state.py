
from typing import TypedDict, Any


class BugSquadState(TypedDict, total=False):
    repo_url: str
    owner: str
    repo: str

    branches: list[Any]
    latest_commit: Any
    commit_sha: str
    commit_details: Any

    files: list[Any]
    prepared_files: list[dict]
    ast_records: list[dict]

    indexing_status: str
    errors: list[str]
