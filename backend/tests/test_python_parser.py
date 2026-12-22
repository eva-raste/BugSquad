
from backend.app.ast.python_parser import PythonASTParser


parser = PythonASTParser()


# TEST 1: Nested functions
print("\n========== TEST 1: NESTED FUNCTIONS ==========")

source = """
def login():
    def validate_credentials():
        def check_password():
            pass
        return check_password()

    return validate_credentials()
"""

result = parser.parse(source)

print(result["functions"][0]["nested_functions"])


# TEST 2: All parameter categories
print("\n========== TEST 2: PARAMETERS ==========")

source = """
def create_user(id, /, name, *args, role="user", **kwargs):
    pass
"""

result = parser.parse(source)

print(result["functions"][0]["parameters"])


# TEST 3: Classes and methods
print("\n========== TEST 3: CLASSES AND METHODS ==========")

source = """
class AuthService:
    def validate_token(self, token):
        return jwt.decode(token)

    async def login(self, username, password):
        pass
"""

result = parser.parse(source)

for class_info in result["classes"]:

    print("Class:", class_info["name"])

    for method in class_info["methods"]:

        print("Method:", method["name"])
        print("Type:", method["type"])
        print("Parameters:", method["parameters"])
        print("Calls:", method["calls"])
