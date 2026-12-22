
from backend.app.services.incremental_indexer import compare_files


previous_files = [
    {
        "path": "main.py",
        "blob_sha": "blob123",
        "size": 1200,
        "language": "Python",
    },
    {
        "path": "utils.py",
        "blob_sha": "blob456",
        "size": 800,
        "language": "Python",
    },
    {
        "path": "old.py",
        "blob_sha": "blob789",
        "size": 500,
        "language": "Python",
    },
]

latest_files = [
    {
        "path": "main.py",
        "blob_sha": "blob123",
        "size": 1200,
        "language": "Python",
    },
    {
        "path": "utils.py",
        "blob_sha": "changed456",
        "size": 900,
        "language": "Python",
    },
    {
        "path": "new.py",
        "blob_sha": "blob999",
        "size": 600,
        "language": "Python",
    },
]

result = compare_files(previous_files, latest_files)

for category, files in result.items():
    print(f"\n{category.upper()}:")

    for file in files:
        print(file["path"])
