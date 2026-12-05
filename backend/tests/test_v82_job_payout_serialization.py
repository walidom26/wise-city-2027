"""V82 regression contract: serialize paid civilian job completions per account.

The account profile row is the shared lock across distinct active job runs.
This guards against moving the daily quota check ahead of that lock.
"""
import ast
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "app" / "main.py"
TREE = ast.parse(SOURCE.read_text(encoding="utf-8"))


def function(name: str) -> ast.FunctionDef:
    found = [
        node for node in TREE.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == name
    ]
    assert len(found) == 1, f"Expected exactly one {name} definition"
    return found[0]


def call_index(node: ast.AST, function_name: str) -> int:
    for index, child in enumerate(ast.walk(node)):
        if isinstance(child, ast.Call):
            target = child.func
            if isinstance(target, ast.Name) and target.id == function_name:
                return index
    return -1


def test_profile_lookup_uses_database_row_lock():
    profile = function("_v22_profile")
    calls = [node for node in ast.walk(profile) if isinstance(node, ast.Call)]
    assert any(
        isinstance(call.func, ast.Attribute)
        and call.func.attr == "with_for_update"
        for call in calls
    ), "Account profile lookup must acquire SELECT FOR UPDATE"


def test_daily_quota_is_checked_only_after_account_lock():
    complete = function("v22_complete_job")
    profile_lock_index = call_index(complete, "_v22_profile")
    assert profile_lock_index >= 0, "Completion must lock the account profile"

    body = complete.body
    lock_statement = next(
        (i for i, stmt in enumerate(body)
         if any(isinstance(n, ast.Call)
                and isinstance(n.func, ast.Name)
                and n.func.id == "_v22_profile"
                for n in ast.walk(stmt))),
        -1,
    )
    quota_statement = next(
        (i for i, stmt in enumerate(body)
         if any(isinstance(n, ast.Call)
                and isinstance(n.func, ast.Attribute)
                and n.func.attr == "count"
                for n in ast.walk(stmt))
         and any(isinstance(n, ast.Name) and n.id == "daily_completed"
                 for n in ast.walk(stmt))),
        -1,
    )
    assert lock_statement >= 0 and quota_statement > lock_statement, (
        "The per-account lock must be acquired before reading the daily "
        "completed-shift count"
    )
