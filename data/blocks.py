import ast
import tempfile
import os
import clang.cindex
from clang.cindex import TranslationUnit

def get_enclosing_block_py(source_code: str, line_number: int, fallback_range: tuple[int, int] | None = None) -> str | None:
    """Find the smallest code block that contains the given line number in Python code.
    
    This function parses Python source code and returns the smallest block of code
    (function or class) that contains the specified line number.
    It prefers deeper (more nested) blocks when multiple blocks contain the line.
    
    Args:
        source_code: The Python source code as a string
        line_number: The line number to find the enclosing block for
        fallback_range: Optional tuple of (start_line, end_line) to use if no block
                       is found containing the line number
        
    Returns:
        The source code of the enclosing block as a string, or None if no block
        contains the given line number and no fallback range is provided
    """
    tree = ast.parse(source_code)
    lines = source_code.splitlines()

    class BlockFinder(ast.NodeVisitor):
        def __init__(self):
            self.function_node = None
            self.class_node = None
            self.function_depth = -1
            self.class_depth = -1

        def generic_visit(self, node):
            if hasattr(node, 'lineno') and hasattr(node, 'end_lineno'):
                decorator_lines = []
                if hasattr(node, 'decorator_list'):
                    decorator_lines = [d.lineno for d in node.decorator_list]

                start_line = min(decorator_lines + [node.lineno])
                end_line = node.end_lineno
                if start_line <= line_number <= end_line:
                    depth = len(list(ast.walk(node)))
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        if depth < self.function_depth or self.function_depth == -1:
                            self.function_node = node
                            self.function_depth = depth
                    elif isinstance(node, ast.ClassDef):
                        if depth < self.class_depth or self.class_depth == -1:
                            self.class_node = node
                            self.class_depth = depth
            super().generic_visit(node)

    ast.increment_lineno(tree, 0)
    finder = BlockFinder()
    finder.visit(tree)

    if finder.function_node:
        node = finder.function_node
        decorator_lines = [d.lineno for d in node.decorator_list] if node.decorator_list else []
        start_line, end_line = min(decorator_lines + [node.lineno]) - 1, node.end_lineno
        print(f"Start line: {start_line}, end line: {end_line}")
        block = "\n".join(lines[start_line:end_line])
        return block

    if finder.class_node:
        node = finder.class_node
        decorator_lines = [d.lineno for d in node.decorator_list] if node.decorator_list else []
        start_line, end_line = min(decorator_lines + [node.lineno]) - 1, node.end_lineno
        block = "\n".join(lines[start_line:end_line])
        return block

    if fallback_range:
        start, end = fallback_range
        return "\n".join(lines[start - 1:end])

    return None

def _get_enclosing_block_cpp(tmp_path: str, tu: TranslationUnit, line_number: int, fallback_range: tuple[int, int] | None = None) -> str | None:
    with open(tmp_path, "r") as f:
        lines = f.readlines()

    enclosing_function = None
    enclosing_class = None

    def find_enclosing_nodes(node):
        nonlocal enclosing_function, enclosing_class

        if node.extent.start.line <= line_number <= node.extent.end.line:
            if node.kind == clang.cindex.CursorKind.CLASS_DECL:
                enclosing_class = node

            if node.kind in (
                clang.cindex.CursorKind.FUNCTION_DECL,
                clang.cindex.CursorKind.CXX_METHOD,
                clang.cindex.CursorKind.CONSTRUCTOR,
                clang.cindex.CursorKind.DESTRUCTOR,
            ):
                enclosing_function = node

            for child in node.get_children():
                find_enclosing_nodes(child)

    find_enclosing_nodes(tu.cursor)

    if enclosing_function:
        func_start = enclosing_function.extent.start.line
        func_end = enclosing_function.extent.end.line
        func_code = "".join(lines[func_start - 1:func_end])
        return func_code
    
    if enclosing_class:
        class_start = enclosing_class.extent.start.line
        class_end = enclosing_class.extent.end.line
        return "".join(lines[class_start - 1:class_end])
    
    if fallback_range:
        start, end = fallback_range
        return "".join(lines[start - 1:end])
    
    return None

def get_enclosing_block_cpp(source_code: str, line_number: int, fallback_range: tuple[int, int] | None = None) -> str | None:
    """Find the smallest code block that contains the given line number in C++ code.
    
    This function parses C++ source code using libclang and returns the source code
    of the smallest block (function or class) that contains the specified line number.
    For class methods, it includes the entire class definition. For functions, it returns
    just the function definition.
    
    Args:
        source_code: The C++ source code as a string
        line_number: The line number to find the enclosing block for
        fallback_range: Optional tuple of (start_line, end_line) to use if no block
                       is found containing the line number
        
    Returns:
        The source code of the enclosing block as a string, or None if no block
        contains the given line number and no fallback range is provided
    """
    with tempfile.NamedTemporaryFile(delete=False, suffix=".cpp", mode="w") as tmp:
        tmp.write(source_code)
        tmp_path = tmp.name

    try:
        index = clang.cindex.Index.create()
        tu = index.parse(tmp_path, args=["-std=c++17"])

        return _get_enclosing_block_cpp(tmp_path, tu, line_number, fallback_range)

    finally:
        os.remove(tmp_path)

def get_enclosing_block_cu(source_code: str, line_number: int, fallback_range: tuple[int, int] | None = None) -> str | None:
    """Find the smallest code block that contains the given line number in Cuda code.
    
    This function parses Cuda source code using libclang and returns the source code
    of the smallest block (function or class) that contains the specified line number.
    For class methods, it includes the entire class definition. For functions, it returns
    just the function definition.
    
    Args:
        source_code: The Cuda source code as a string
        line_number: The line number to find the enclosing block for
        fallback_range: Optional tuple of (start_line, end_line) to use if no block
                       is found containing the line number
        
    Returns:
        The source code of the enclosing block as a string, or None if no block
        contains the given line number and no fallback range is provided
    """
    with tempfile.NamedTemporaryFile(delete=False, suffix=".cu", mode="w") as tmp:
        tmp.write(source_code)
        tmp_path = tmp.name

    try:
        index = clang.cindex.Index.create()
        tu = index.parse(tmp_path, args=["-x", "cuda", "--cuda-host-only","-std=c++17"])

        return _get_enclosing_block_cpp(tmp_path, tu, line_number, fallback_range)

    finally:
        os.remove(tmp_path)

if __name__ == "__main__":
    code = """def test_erfc(self):
        def fn(x):
            return torch.erfc(x)

        self.common(fn, (torch.randn(8, 8),))

    @skip_if_halide  # erfinv not implemented
    @xfail_if_triton_cpu
    def test_erfinv(self):
        def fn(x):
            return torch.erfinv(x)

        # domain for erfinv is (-1, 1)
        x = torch.empty(8, 8).uniform_(-1, 1)
        self.common(fn, (x,))
    """
    print(get_enclosing_block_py(code, 11))
