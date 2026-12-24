
import json

from backend.app.core.database import get_connection


def save_ast_record(
    repository_id,
    commit_sha,
    file_path,
    blob_sha,
    language,
    ast_data,
):
    """
    Saves or updates the AST record for a repository file.
    """

    connection = get_connection()

    try:
        connection.execute(
            """
            INSERT INTO ast_records (
                repository_id,
                commit_sha,
                file_path,
                blob_sha,
                language,
                ast_data
            )
            VALUES (?, ?, ?, ?, ?, ?)

            ON CONFLICT(repository_id, commit_sha, file_path)
            DO UPDATE SET
                blob_sha = excluded.blob_sha,
                language = excluded.language,
                ast_data = excluded.ast_data
            """,
            (
                repository_id,
                commit_sha,
                file_path,
                blob_sha,
                language,
                json.dumps(ast_data),
            ),
        )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
