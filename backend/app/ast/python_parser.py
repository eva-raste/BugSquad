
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

        # Keep extraction state local to this parsing operation.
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

        self.imports.sort(key=lambda item: item["line"])

    # --------------------------------------------------
    # 2. FUNCTION CALL EXTRACTION
    # --------------------------------------------------

    def _extract_calls(self, node: ast.AST) -> list:
        """
        Extract calls belonging directly to this function.

        Do not include calls inside nested functions or classes.
        """

        calls = []
        self_outer = self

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

    # --------------------------------------------------
    # 5. PARAMETER EXTRACTION
    # --------------------------------------------------

    def _extract_parameters(self, node) -> dict:
        """
        Extract all Python function parameter categories.
        """

        return {
            "positional_only": [
                arg.arg for arg in node.args.posonlyargs
            ],

            "positional_or_keyword": [
                arg.arg for arg in node.args.args
            ],

            "var_positional": (
                node.args.vararg.arg
                if node.args.vararg else None
            ),

            "keyword_only": [
                arg.arg for arg in node.args.kwonlyargs
            ],

            "var_keyword": (
                node.args.kwarg.arg
                if node.args.kwarg else None
            ),
        }

    # --------------------------------------------------
    # 6. NESTED FUNCTION EXTRACTION
    # --------------------------------------------------

    def _extract_nested_functions(self, parent_node):
        """
        Extract nested functions recursively.

        Preserves parent-child hierarchy.
        """

        nested = []

        for child in parent_node.body:

            if isinstance(
                child,
                (ast.FunctionDef, ast.AsyncFunctionDef)
            ):

                nested.append(
                    self._extract_function_metadata(child)
                )

        return nested

    # --------------------------------------------------
    # 7. FUNCTION METADATA
    # --------------------------------------------------

    def _extract_function_metadata(
        self,
        node: ast.FunctionDef | ast.AsyncFunctionDef
    ) -> dict:
        """
        Extract complete metadata for a function or method.
        """

        return {
            "name": node.name,

            "type": (
                "async_function"
                if isinstance(node, ast.AsyncFunctionDef)
                else "function"
            ),

            "start_line": node.lineno,
            "end_line": node.end_lineno,

            "parameters": self._extract_parameters(node),

            "decorators": [
                self._get_call_name(decorator)
                for decorator in node.decorator_list
            ],

            "calls": self._extract_calls(node),

            "nested_functions": self._extract_nested_functions(node),
        }
