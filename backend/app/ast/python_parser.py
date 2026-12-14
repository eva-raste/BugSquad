
import ast
from typing import Any


class PythonASTParser:
    """
    Extracts structural metadata from Python source code.

    Original source code is processed only in memory.
    Only extracted metadata is returned.
    """

    def parse(self, source_code: str) -> dict[str, Any]:
        """
        Parse Python source code and extract AST metadata.
        """

        try:
            tree = ast.parse(source_code)

        except SyntaxError as error:
            return {
                "status": "failed",
                "error": {
                    "message": error.msg,
                    "line": error.lineno,
                    "column": error.offset,
                },
            }

        self.imports = []
        self.classes = []
        self.functions = []

        self._extract_imports(tree)
        self._extract_classes(tree)
        self._extract_functions(tree)

        return {
            "status": "success",
            "language": "Python",
            "imports": self.imports,
            "classes": self.classes,
            "functions": self.functions,
        }

    # --------------------------------------------------
    # 1. IMPORT EXTRACTION
    # --------------------------------------------------

    def _extract_imports(self, tree: ast.AST):
        """
        Extract import and from-import statements.
        """

        for node in ast.walk(tree):

            if isinstance(node, ast.Import):

                for alias in node.names:
                    self.imports.append({
                        "module": alias.name,
                        "alias": alias.asname,
                        "type": "import",
                        "line": node.lineno,
                    })

            elif isinstance(node, ast.ImportFrom):

                for alias in node.names:
                    self.imports.append({
                        "module": node.module,
                        "name": alias.name,
                        "alias": alias.asname,
                        "type": "from_import",
                        "level": node.level,
                        "line": node.lineno,
                    })

    # --------------------------------------------------
    # 2. FUNCTION CALL EXTRACTION
    # --------------------------------------------------

    def _extract_calls(self, node: ast.AST) -> list:
        """
        Extract calls belonging directly to this function.
        Do not include calls inside nested functions or classes.
        """

        calls = []

        class CallVisitor(ast.NodeVisitor):

            def visit_Call(self, call_node):
                calls.append({
                    "name": self_outer._get_call_name(call_node.func),
                    "line": call_node.lineno,
                })

                self.generic_visit(call_node)

            def visit_FunctionDef(self, child):
                if child is node:
                    self.generic_visit(child)

            def visit_AsyncFunctionDef(self, child):
                if child is node:
                    self.generic_visit(child)

            def visit_ClassDef(self, child):
                return

        self_outer = self

        CallVisitor().visit(node)

        return sorted(calls, key=lambda call: call["line"])

    def _get_call_name(self, node: ast.AST) -> str:
        """
        Convert an AST call expression into a readable name.

        Examples:
            authenticate() -> authenticate
            jwt.decode() -> jwt.decode
            obj.method() -> obj.method
        """

        if isinstance(node, ast.Name):
            return node.id

        if isinstance(node, ast.Attribute):
            parent = self._get_call_name(node.value)
            return f"{parent}.{node.attr}"

        if isinstance(node, ast.Call):
            return self._get_call_name(node.func)

        return "unknown"

    # --------------------------------------------------
    # 3. CLASS AND METHOD EXTRACTION
    # --------------------------------------------------

    def _extract_classes(self, tree: ast.AST):
        """
        Extract classes, their methods and class metadata.
        """

        for node in ast.walk(tree):

            if isinstance(node, ast.ClassDef):

                methods = []

                for child in node.body:

                    if isinstance(
                        child,
                        (ast.FunctionDef, ast.AsyncFunctionDef)
                    ):

                        methods.append(
                            self._extract_function_metadata(child)
                        )

                self.classes.append({
                    "name": node.name,
                    "start_line": node.lineno,
                    "end_line": node.end_lineno,
                    "bases": [
                        self._get_call_name(base)
                        for base in node.bases
                    ],
                    "decorators": [
                        self._get_call_name(decorator)
                        for decorator in node.decorator_list
                    ],
                    "methods": methods,
                })

    # --------------------------------------------------
    # 4. FUNCTION AND NESTED FUNCTION EXTRACTION
    # --------------------------------------------------

    def _extract_functions(self, tree: ast.AST):
        """
        Extract only module-level functions.
        Nested functions are handled recursively.
        """

        for node in tree.body:

            if isinstance(
                node,
                (ast.FunctionDef, ast.AsyncFunctionDef)
            ):
                self.functions.append(
                    self._extract_function_metadata(node)
                )

    def _is_class_method(
        self,
        node: ast.AST,
        tree: ast.AST
    ) -> bool:
        """
        Check whether a function belongs to a class.
        """

        for parent in ast.walk(tree):

            if isinstance(parent, ast.ClassDef):
                if node in parent.body:
                    return True

        return False

    def _extract_function_metadata(
        self,
        node: ast.FunctionDef | ast.AsyncFunctionDef
    ) -> dict:

        nested_functions = []

        for child in ast.walk(node):

            if child is node:
                continue

            if isinstance(
                child,
                (ast.FunctionDef, ast.AsyncFunctionDef)
            ):

                nested_functions.append({
                    "name": child.name,
                    "start_line": child.lineno,
                    "end_line": child.end_lineno,
                })

        return {
            "name": node.name,
            "type": (
                "async_function"
                if isinstance(node, ast.AsyncFunctionDef)
                else "function"
            ),
            "start_line": node.lineno,
            "end_line": node.end_lineno,
            "parameters": [
                argument.arg
                for argument in node.args.args
            ],
            "decorators": [
                self._get_call_name(decorator)
                for decorator in node.decorator_list
            ],
            "calls": self._extract_calls(node),
            "nested_functions": nested_functions,
        }
