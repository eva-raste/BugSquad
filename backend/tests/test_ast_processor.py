
from backend.app.services.ast_processor import ASTProcessor


processor = ASTProcessor()

source_code = """
import jwt

class AuthService:

    def validate_token(self, token):
        return jwt.decode(token, "secret")

def login(username, password):
    return authenticate(username, password)
"""

result = processor.process_file(
    repository_id=1,
    commit_sha="test_commit_123",
    file_path="auth.py",
    blob_sha="auth_blob_123",
    language="Python",
    source_code=source_code,
)

print("Processing result:")
print(result["status"])

if result["status"] == "success":
    print("\nExtracted classes:")
    for cls in result["ast_data"]["classes"]:
        print(cls["name"])

    print("\nExtracted functions:")
    for function in result["ast_data"]["functions"]:
        print(function["name"])
