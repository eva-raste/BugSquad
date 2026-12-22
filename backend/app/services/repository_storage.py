
from backend.app.core.database import get_connection


def save_repository(owner, name, url):
    """
    Saves a repository if it does not exist.
    Updates its URL if it already exists.

    Returns the repository ID.
    """

    connection = get_connection()

    try:
        connection.execute(
            """
            INSERT INTO repositories (owner, name, url)
            VALUES (?, ?, ?)

            ON CONFLICT(owner, name)
            DO UPDATE SET
                url = excluded.url,
                updated_at = CURRENT_TIMESTAMP
            """,
            (owner, name, url),
        )

        repository = connection.execute(
            """
            SELECT id
            FROM repositories
            WHERE owner = ? AND name = ?
            """,
            (owner, name),
        ).fetchone()

        connection.commit()

        return repository["id"]

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def update_commit_metadata(
    repository_id,
    default_branch,
    commit_sha,
    commit_message,
    author_name,
    committed_at,
):
    """
    Updates the latest indexed commit information
    for an existing repository.
    """

    connection = get_connection()

    try:
        connection.execute(
            """
            UPDATE repositories
            SET default_branch = ?,
                commit_sha = ?,
                commit_message = ?,
                author_name = ?,
                committed_at = ?,
                indexed_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                default_branch,
                commit_sha,
                commit_message,
                author_name,
                committed_at,
                repository_id,
            ),
        )

        if connection.total_changes == 0:
            raise ValueError(
                f"Repository with ID {repository_id} does not exist."
            )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()



def save_repository_files(repository_id, commit_sha, files):
    """
    Saves metadata for repository files belonging to a commit.

    Expected file format:
    [
        {
            "path": "src/main.py",
            "blob_sha": "abc123",
            "size": 1200,
            "language": "Python"
        }
    ]
    """

    connection = get_connection()

    try:
        for file in files:
            connection.execute(
                """
                INSERT INTO repository_files (
                    repository_id,
                    commit_sha,
                    path,
                    blob_sha,
                    size,
                    language
                )
                VALUES (?, ?, ?, ?, ?, ?)

                ON CONFLICT(repository_id, commit_sha, path)
                DO UPDATE SET
                    blob_sha = excluded.blob_sha,
                    size = excluded.size,
                    language = excluded.language
                """,
                (
                    repository_id,
                    commit_sha,
                    file["path"],
                    file.get("blob_sha"),
                    file.get("size"),
                    file.get("language"),
                ),
            )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_repository_files(repository_id, commit_sha):
    """
    Retrieves file metadata for a specific repository commit.
    """

    connection = get_connection()

    try:
        records = connection.execute(
            """
            SELECT path, blob_sha, size, language
            FROM repository_files
            WHERE repository_id = ?
              AND commit_sha = ?
            """,
            (repository_id, commit_sha),
        ).fetchall()

        return [dict(record) for record in records]

    finally:
        connection.close()
