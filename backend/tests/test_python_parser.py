from backend.app.ast.python_parser import PythonASTParser

source_code = """
import jwt
from datetime import datetime

class AuthService:

    def validate_token(self, token):
        decoded = jwt.decode(token)
        return decoded

async def login(username, password):

    def check_credentials():
        return authenticate(username, password)

    return check_credentials()
"""

parser = PythonASTParser()

result = parser.parse(source_code)

import json

print(json.dumps(result, indent=4))
