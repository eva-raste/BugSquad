
import os
from pathlib import Path

from dotenv import load_dotenv


# Locate the BugSquad root directory
PROJECT_ROOT = Path(__file__).resolve().parents[3]

# Load environment variables
load_dotenv(PROJECT_ROOT / ".env")


# GitHub configuration
GITHUB_PERSONAL_ACCESS_TOKEN = os.getenv(
    "GITHUB_PERSONAL_ACCESS_TOKEN"
)

GITHUB_MCP_IMAGE = os.getenv(
    "GITHUB_MCP_IMAGE",
    "ghcr.io/github/github-mcp-server"
)

GITHUB_MCP_MODE = os.getenv(
    "GITHUB_MCP_MODE",
    "stdio"
)


def get_github_token() -> str:
    """Return GitHub token or raise an error if missing."""

    if not GITHUB_PERSONAL_ACCESS_TOKEN:
        raise ValueError(
            "GITHUB_PERSONAL_ACCESS_TOKEN is missing. "
            "Please configure it in the root .env file."
        )

    return GITHUB_PERSONAL_ACCESS_TOKEN


# OpenAI configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

OPENAI_EMBEDDING_MODEL = "text-embedding-3-small"


def get_openai_api_key() -> str:
    """Return OpenAI API key or raise an error if missing."""

    if not OPENAI_API_KEY:
        raise ValueError(
            "OPENAI_API_KEY is missing. "
            "Please configure it in the root .env file."
        )

    return OPENAI_API_KEY
