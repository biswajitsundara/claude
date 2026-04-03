#!/usr/bin/env python3
"""
analyze.py — static code metrics for the code-review skill.

Usage:
    python3 scripts/analyze.py <filepath>

Output:
    JSON to stdout with metrics Claude uses to guide the review.

What it measures:
    - Line count (total, blank, code)
    - Function/method count
    - Cyclomatic complexity per function (Python only, via ast)
    - Import/dependency list
    - TODO/FIXME/HACK comment count

Supported languages: Python (full analysis), JS/TS/Go (line count + imports).
For unsupported languages: line count and raw import-like lines only.
"""

import ast
import json
import re
import sys
from pathlib import Path


# ── Helpers ──────────────────────────────────────────────────────────────────

def count_lines(source: str) -> dict:
    lines = source.splitlines()
    blank = sum(1 for l in lines if not l.strip())
    return {
        "total": len(lines),
        "blank": blank,
        "code": len(lines) - blank,
    }


def find_todos(source: str) -> list[dict]:
    """Return every TODO/FIXME/HACK with its line number and text."""
    pattern = re.compile(r"(TODO|FIXME|HACK|XXX)[:\s]*(.*)", re.IGNORECASE)
    results = []
    for i, line in enumerate(source.splitlines(), 1):
        m = pattern.search(line)
        if m:
            results.append({
                "line": i,
                "kind": m.group(1).upper(),
                "text": m.group(2).strip()[:120],
            })
    return results


# ── Python analysis ───────────────────────────────────────────────────────────

def cyclomatic_complexity(node: ast.AST) -> int:
    """
    Approximate cyclomatic complexity for a function node.
    Counts: if, elif, for, while, except, with, assert, and, or, ternary.
    Starting complexity is 1.
    """
    count = 1
    for child in ast.walk(node):
        if isinstance(child, (
            ast.If, ast.For, ast.While, ast.ExceptHandler,
            ast.With, ast.Assert,
        )):
            count += 1
        elif isinstance(child, ast.BoolOp):
            # Each extra operand in `and`/`or` adds a branch
            count += len(child.values) - 1
        elif isinstance(child, ast.IfExp):
            # Ternary expression
            count += 1
    return count


def analyse_python(source: str, filepath: Path) -> dict:
    try:
        tree = ast.parse(source, filename=str(filepath))
    except SyntaxError as e:
        return {"error": f"Syntax error — cannot parse: {e}"}

    functions = []
    imports = []

    for node in ast.walk(tree):
        # Collect functions and methods
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            end = getattr(node, "end_lineno", None)
            length = (end - node.lineno + 1) if end else None
            cc = cyclomatic_complexity(node)
            functions.append({
                "name": node.name,
                "line": node.lineno,
                "length_lines": length,
                "complexity": cc,
                "is_async": isinstance(node, ast.AsyncFunctionDef),
            })

        # Collect imports
        elif isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            imports.append(mod)

    # Sort functions by complexity descending so Claude sees hotspots first
    functions.sort(key=lambda f: f["complexity"], reverse=True)

    # Unique top-level packages only
    packages = sorted({imp.split(".")[0] for imp in imports if imp})

    complexity_warning = [
        f for f in functions if f["complexity"] >= 10
    ]
    long_functions = [
        f for f in functions if f.get("length_lines") and f["length_lines"] > 40
    ]

    return {
        "language": "python",
        "function_count": len(functions),
        "functions": functions[:20],        # cap at 20 to avoid huge output
        "packages": packages,
        "package_count": len(packages),
        "high_complexity_functions": complexity_warning,
        "long_functions": long_functions,   # >40 lines — candidates for split
    }


# ── JavaScript / TypeScript analysis ─────────────────────────────────────────

def analyse_js(source: str) -> dict:
    # Count function-like constructs (rough)
    func_patterns = [
        r"\bfunction\s+\w+\s*\(",
        r"\bconst\s+\w+\s*=\s*(async\s*)?\(",
        r"\bconst\s+\w+\s*=\s*(async\s*)?\w+\s*=>",
        r"^\s*(async\s+)?\w+\s*\([^)]*\)\s*\{",
    ]
    func_count = 0
    for pat in func_patterns:
        func_count += len(re.findall(pat, source, re.MULTILINE))

    # Imports
    import_matches = re.findall(
        r"""(?:import\s+.*?from\s+['"]([^'"]+)['"]|require\s*\(\s*['"]([^'"]+)['"]\s*\))""",
        source,
    )
    packages = sorted({m[0] or m[1] for m in import_matches if (m[0] or m[1])})

    # Flag dangerous patterns
    dangers = []
    if re.search(r"dangerouslySetInnerHTML", source):
        dangers.append("dangerouslySetInnerHTML detected — verify XSS risk")
    if re.search(r"eval\s*\(", source):
        dangers.append("eval() detected — high security risk")
    if re.search(r"innerHTML\s*=", source):
        dangers.append("innerHTML assignment — potential XSS")
    if re.search(r"\bconsole\.(log|warn|error)\b", source):
        dangers.append("console statements present — remove before production")

    return {
        "language": "javascript/typescript",
        "estimated_function_count": func_count,
        "packages": packages,
        "package_count": len(packages),
        "flagged_patterns": dangers,
    }


# ── Go analysis ───────────────────────────────────────────────────────────────

def analyse_go(source: str) -> dict:
    func_count = len(re.findall(r"^func\s+", source, re.MULTILINE))
    imports = re.findall(r'"([^"]+)"', source)
    # Filter to only import-looking strings (contain /)
    packages = sorted({i for i in imports if "/" in i or "." in i})

    dangers = []
    if re.search(r"\bpanic\s*\(", source):
        dangers.append("panic() calls detected — verify these are intentional")
    if re.search(r",\s*_\s*:?=", source):
        dangers.append("Ignored error return values detected (_ = ...)")

    return {
        "language": "go",
        "function_count": func_count,
        "packages": packages,
        "package_count": len(packages),
        "flagged_patterns": dangers,
    }


# ── Generic fallback ──────────────────────────────────────────────────────────

def analyse_generic(source: str, ext: str) -> dict:
    return {
        "language": ext or "unknown",
        "note": "Full analysis not available for this language. Line counts and TODOs only.",
    }


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    if len(sys.argv) < 2:
        print(json.dumps({"error": "Usage: analyze.py <filepath>"}))
        sys.exit(1)

    filepath = Path(sys.argv[1])

    if not filepath.exists():
        print(json.dumps({"error": f"File not found: {filepath}"}))
        sys.exit(1)

    try:
        source = filepath.read_text(encoding="utf-8", errors="replace")
    except Exception as e:
        print(json.dumps({"error": f"Could not read file: {e}"}))
        sys.exit(1)

    ext = filepath.suffix.lower()

    result = {
        "file": str(filepath),
        "lines": count_lines(source),
        "todos": find_todos(source),
        "todo_count": len(find_todos(source)),
    }

    if ext == ".py":
        result.update(analyse_python(source, filepath))
    elif ext in {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}:
        result.update(analyse_js(source))
    elif ext == ".go":
        result.update(analyse_go(source))
    else:
        result.update(analyse_generic(source, ext.lstrip(".")))

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
