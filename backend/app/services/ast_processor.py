
from backend.app.ast.python_parser import PythonASTParser
from backend.app.services.ast_storage import save_ast_record


class ASTProcessor:

    def __init__(self):
        self.parser = PythonASTParser()

    def process_file(
        self,
        repository_id,
        commit_sha,
        file_path,
        blob_sha,
        language,
        source_code,
    ):
        """
        Parses a source file and stores its AST metadata.
        """

        # Currently, only Python files are supported.
        if language.lower() != "python":
            return {
                "status": "skipped",
                "reason": "Unsupported language",
                "file_path": file_path,
            }

        # Parse source code.
        ast_data = self.parser.parse(source_code)

        # Do not store invalid AST records.
        if ast_data["status"] != "success":
            return {
                "status": "failed",
                "file_path": file_path,
                "error": ast_data["error"],
            }

        # Store extracted AST metadata.
        save_ast_record(
            repository_id=repository_id,
            commit_sha=commit_sha,
            file_path=file_path,
            blob_sha=blob_sha,
            language=language,
            ast_data=ast_data,
        )

        return {
            "status": "success",
            "file_path": file_path,
            "ast_data": ast_data,
        }
