
from backend.app.services.repository_storage import get_repository_files

files = get_repository_files(
    repository_id=1,
    commit_sha="test_commit_123",
)

print("\nRetrieved repository files:")

for file in files:
    print(file)
