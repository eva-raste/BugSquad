
from backend.app.agents.github_agent import parse_github_url
from backend.app.services.ast_processor import ASTProcessor
from backend.app.services.repository_storage import save_repository

def test_valid_github_url():
    owner, repo = parse_github_url(
        "https://github.com/octocat/Hello-World"
    )

    assert owner == "octocat"
    assert repo == "Hello-World"


def test_github_url_with_git_suffix():
    owner, repo = parse_github_url(
        "https://github.com/octocat/Hello-World.git"
    )

    assert owner == "octocat"
    assert repo == "Hello-World"


def test_invalid_github_url():
    try:
        parse_github_url("https://example.com/test/repo")
        assert False, "Expected ValueError"
    except ValueError:
        pass

repo_url = "https://github.com/eva-raste/RAG_QnA_bot"

owner, repo = parse_github_url(repo_url)

print("Owner:", owner)
print("Repository:", repo)