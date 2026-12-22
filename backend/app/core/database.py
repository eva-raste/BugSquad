
import sqlite3
from pathlib import Path


# Project root: D:\projects\BugSquad
PROJECT_ROOT = Path(__file__).resolve().parents[3]

# Database location
DATA_DIR = PROJECT_ROOT / "backend" / "data"
DB_PATH = DATA_DIR / "bugsquad.db"


def get_connection():
    """
    Creates and returns a SQLite database connection.
    """

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def add_missing_columns(connection, table, columns):
    """
    Adds columns that do not already exist.
    Useful for migrating existing databases.
    """

    existing_columns = {
        row["name"]
        for row in connection.execute(
            f"PRAGMA table_info({table})"
        ).fetchall()
    }

    for column_name, column_definition in columns.items():

        if column_name not in existing_columns:
            connection.execute(
                f"ALTER TABLE {table} "
                f"ADD COLUMN {column_name} {column_definition}"
            )


def migrate_old_schema(connection):
    """
    Migrates the old schema:

        repositories -> commits -> repository_files

    Into:

        repositories -> repository_files

    Keeps the latest indexed commit and its file metadata.
    """

    # Add commit-related metadata to repositories.
    add_missing_columns(
        connection,
        "repositories",
        {
            "default_branch": "TEXT",
            "commit_sha": "TEXT",
            "commit_message": "TEXT",
            "author_name": "TEXT",
            "committed_at": "TEXT",
            "indexed_at": "TEXT",
        },
    )

    file_columns = {
        row["name"]
        for row in connection.execute(
            "PRAGMA table_info(repository_files)"
        ).fetchall()
    }

    # Migrate only if repository_files still uses commit_id.
    if "commit_id" not in file_columns:
        return

    # Find the latest indexed commit for every repository.
    repositories = connection.execute(
        "SELECT id FROM repositories"
    ).fetchall()

    latest_commits = {}

    for repository in repositories:

        repository_id = repository["id"]

        commit = connection.execute(
            """
            SELECT *
            FROM commits
            WHERE repository_id = ?
            ORDER BY indexed_at DESC, id DESC
            LIMIT 1
            """,
            (repository_id,),
        ).fetchone()

        if commit is None:
            continue

        latest_commits[repository_id] = commit

        # Move latest commit metadata into repositories.
        connection.execute(
            """
            UPDATE repositories
            SET commit_sha = ?,
                commit_message = ?,
                author_name = ?,
                committed_at = ?,
                indexed_at = ?
            WHERE id = ?
            """,
            (
                commit["sha"],
                commit["message"],
                commit["author_name"],
                commit["committed_at"],
                commit["indexed_at"],
                repository_id,
            ),
        )

    # Create the new repository_files structure.
    connection.execute(
        "DROP TABLE IF EXISTS repository_files_new"
    )

    connection.execute(
        """
        CREATE TABLE repository_files_new (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            repository_id INTEGER NOT NULL,
            commit_sha TEXT NOT NULL,

            path TEXT NOT NULL,
            blob_sha TEXT,
            size INTEGER,
            language TEXT,

            FOREIGN KEY(repository_id)
                REFERENCES repositories(id)
                ON DELETE CASCADE,

            UNIQUE(repository_id, commit_sha, path)
        )
        """
    )

    # Preserve file metadata from the latest indexed commit only.
    for repository_id, commit in latest_commits.items():

        connection.execute(
            """
            INSERT INTO repository_files_new (
                repository_id,
                commit_sha,
                path,
                blob_sha,
                size,
                language
            )
            SELECT
                ?,
                ?,
                rf.path,
                rf.blob_sha,
                rf.size,
                rf.language
            FROM repository_files rf
            WHERE rf.commit_id = ?
            """,
            (
                repository_id,
                commit["sha"],
                commit["id"],
            ),
        )

    # Replace the old table.
    connection.execute("DROP TABLE repository_files")

    connection.execute(
        """
        ALTER TABLE repository_files_new
        RENAME TO repository_files
        """
    )

    # Commit metadata now lives in repositories.
    connection.execute("DROP TABLE commits")

    print("Old database schema migrated successfully.")


def create_tables(connection):
    """
    Creates the current BugSquad database schema.
    """

    # Repository metadata and latest indexed commit.
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS repositories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            owner TEXT NOT NULL,
            name TEXT NOT NULL,
            url TEXT NOT NULL,

            default_branch TEXT,

            commit_sha TEXT,
            commit_message TEXT,
            author_name TEXT,
            committed_at TEXT,
            indexed_at TEXT,

            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,

            UNIQUE(owner, name)
        )
        """
    )

    # Repository file metadata.
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS repository_files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            repository_id INTEGER NOT NULL,
            commit_sha TEXT NOT NULL,

            path TEXT NOT NULL,
            blob_sha TEXT,
            size INTEGER,
            language TEXT,

            FOREIGN KEY(repository_id)
                REFERENCES repositories(id)
                ON DELETE CASCADE,

            UNIQUE(repository_id, commit_sha, path)
        )
        """
    )

    # AST records extracted from source files.
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS ast_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            repository_id INTEGER NOT NULL,
            commit_sha TEXT NOT NULL,

            file_path TEXT NOT NULL,
            blob_sha TEXT,
            language TEXT NOT NULL,

            ast_data TEXT NOT NULL,

            created_at TEXT DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY(repository_id)
                REFERENCES repositories(id)
                ON DELETE CASCADE,

            UNIQUE(repository_id, commit_sha, file_path)
        )
        """
    )

    # Indexes for efficient lookups.
    connection.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_repository_files_commit
        ON repository_files(repository_id, commit_sha)
        """
    )

    connection.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_ast_records_commit
        ON ast_records(repository_id, commit_sha)
        """
    )


def initialize_database():
    """
    Initializes the BugSquad database.

    Also migrates the previous schema when necessary.
    """

    connection = get_connection()

    try:
        # Disable foreign keys temporarily for migration.
        connection.execute("PRAGMA foreign_keys = OFF")

        connection.execute("BEGIN")

        # Create repositories first if this is a fresh database.
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS repositories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner TEXT NOT NULL,
                name TEXT NOT NULL,
                url TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(owner, name)
            )
            """
        )

        # Migrate old schema if necessary.
        migrate_old_schema(connection)

        # Ensure all current tables and indexes exist.
        create_tables(connection)

        connection.commit()

        # Re-enable foreign key enforcement.
        connection.execute("PRAGMA foreign_keys = ON")

        # Verify foreign key integrity.
        violations = connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        if violations:
            raise RuntimeError(
                f"Foreign key violations detected: {violations}"
            )

        print("Database initialized successfully.")
        print(f"Database location: {DB_PATH}")

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    initialize_database()
