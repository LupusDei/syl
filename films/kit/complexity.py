"""How branched is the code? Cyclomatic complexity of every function in Python and Swift: python3 films/kit/complexity.py [files ...]
Prints everything above 5, the limit the user asks to be told about."""
from __future__ import annotations

import ast
import glob
import os
import re
import sys

COUNT = (ast.If, ast.For, ast.While, ast.IfExp, ast.ExceptHandler, ast.Assert)
LIMIT = 5
SWIFT_BRANCH = re.compile(r"\b(?:if|guard|for|while|case|catch)\b|&&|\|\||\?\?|\s\?\s")
SWIFT_START = re.compile(r"\b(?:func\s+(\w+)|(init)\s*\()")


def score(function: ast.AST) -> int:
    n = 1
    for node in ast.walk(function):
        n += isinstance(node, COUNT)
        n += len(node.values) - 1 if isinstance(node, ast.BoolOp) else 0
        n += 1 + len(node.ifs) if isinstance(node, ast.comprehension) else 0
    return n


def python(source: str) -> list[tuple[int, str]]:
    return [(score(f), f.name) for f in ast.walk(ast.parse(source)) if isinstance(f, ast.FunctionDef)]


def braces(source: str, at: int) -> str:
    """Everything between the braces of the function that begins here."""
    begin, depth = source.index("{", at), 0
    for i in range(begin, len(source)):
        depth += {"{": 1, "}": -1}.get(source[i], 0)
        if depth == 0:
            return source[begin:i + 1]
    return source[begin:]


def swift(source: str) -> list[tuple[int, str]]:
    """Counted without comments and texts, so that words in them do not matter."""
    plain = re.sub(r'"(?:\\.|[^"\\])*"', '""', re.sub(r"//[^\n]*", "", source))
    return [(1 + len(SWIFT_BRANCH.findall(braces(plain, m.start()))), m.group(1) or m.group(2)) for m in SWIFT_START.finditer(plain)]


def functions(path: str) -> list[tuple[int, str]]:
    with open(path) as file:
        found = (swift if path.endswith(".swift") else python)(file.read())
    return [(n, f"{os.path.basename(path)}:{name}") for n, name in found]


def every_file() -> list[str]:
    """Everything below films/, except the old scripts among the private things."""
    films = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    found = [path for kind in ("*.py", "*.swift") for path in glob.glob(os.path.join(films, "**", kind), recursive=True)]
    return sorted(path for path in found if not path.startswith(os.path.join(films, "private")))


def measured(paths: list[str]) -> list[tuple[int, str]]:
    return sorted(f for p in paths for f in functions(p))


def main(paths: list[str]) -> None:
    found = measured(paths or every_file())
    print(f"{len(found)} functions, highest {found[-1]}, above {LIMIT}:", [f for f in found if f[0] > LIMIT] or "none")


if __name__ == "__main__":
    main(sys.argv[1:])
