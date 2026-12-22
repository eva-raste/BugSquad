
def compare_files(previous_files, latest_files):
    """
    Compares files from two repository commits.

    Returns:
        unchanged: Files whose blob SHA has not changed.
        modified: Files whose blob SHA has changed.
        new: Files not present in the previous commit.
        deleted: Files no longer present in the latest commit.
    """

    previous_map = {
        file["path"]: file
        for file in previous_files
    }

    latest_map = {
        file["path"]: file
        for file in latest_files
    }

    unchanged = []
    modified = []
    new = []
    deleted = []

    for path, latest_file in latest_map.items():

        previous_file = previous_map.get(path)

        if previous_file is None:
            new.append(latest_file)

        elif previous_file["blob_sha"] == latest_file["blob_sha"]:
            unchanged.append(latest_file)

        else:
            modified.append(latest_file)

    for path, previous_file in previous_map.items():

        if path not in latest_map:
            deleted.append(previous_file)

    return {
        "unchanged": unchanged,
        "modified": modified,
        "new": new,
        "deleted": deleted,
    }
