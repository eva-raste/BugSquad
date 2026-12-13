
from app.agents.github_agent import parse_github_url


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
