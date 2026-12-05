"""V84 regression checks for SQLite write-serialized civilian job completion."""
import ast
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "app" / "main.py"
TREE = ast.parse(SOURCE.read_text(encoding="utf-8"))


def named_function(name: str):
    matches = [
        node for node in TREE.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == name
    ]
    assert len(matches) == 1, f"Expected one {name} definition"
    return matches[0]


def test_serialized_write_dependency_acquires_sqlite_immediate_lock():
    dependency = named_function("serialized_write_db_dep")
    source = ast.unparse(dependency)
    assert 'dialect.name == "sqlite"' in source
    assert 'exec_driver_sql("BEGIN IMMEDIATE")' in source


def test_paid_job_completion_uses_serialized_write_dependency():
    endpoint = named_function("v22_complete_job")
    source = ast.unparse(endpoint)
    assert "Depends(serialized_write_db_dep)" in source
    assert source.index("Depends(serialized_write_db_dep)") < source.index(
        "select(JobRun)"
    )
