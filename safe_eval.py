# Run ONE pandas expression written by the AI, but only after checking it is safe.
# Allowed: read-only pandas on `df` (filter, group, sort, sum, mean, ...). Blocked: imports,
# files, network, eval/query, private attributes, writing to disk, lambdas.
import ast

import pandas as pd

import config

_ALLOWED_NODES = (
    ast.Expression, ast.Call, ast.Attribute, ast.Name, ast.Load, ast.Constant, ast.Subscript,
    ast.Slice, ast.Compare, ast.BoolOp, ast.BinOp, ast.UnaryOp, ast.keyword, ast.List, ast.Tuple,
    ast.Dict, ast.And, ast.Or, ast.Not, ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE,
    ast.In, ast.NotIn, ast.Is, ast.IsNot, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv,
    ast.Mod, ast.Pow, ast.USub, ast.UAdd, ast.BitAnd, ast.BitOr, ast.Invert,
)
_ALLOWED_NAMES = {"df", "pd", "True", "False", "None"}
_PD_FUNCS = {"to_datetime", "to_numeric", "Timestamp", "Timedelta", "DateOffset", "NA", "cut", "qcut",
             "concat", "crosstab", "pivot_table", "isna", "notna", "Grouper", "NamedAgg"}
_BLOCKED_ATTRS = {"eval", "query", "pipe", "apply", "applymap", "map", "transform", "plot", "style",
                  "system", "popen", "open", "io", "options", "set_option", "api", "util", "core",
                  "compat", "testing", "errors", "attrs", "flags"}


class UnsafeCode(ValueError):
    pass


def check(code: str) -> ast.Expression:
    code = (code or "").strip()
    if not code:
        raise UnsafeCode("AI kichhi code dela nahin.")
    if len(code) > config.MAX_CODE_CHARS:
        raise UnsafeCode("Code bahut lamba.")
    try:
        tree = ast.parse(code, mode="eval")
    except SyntaxError as e:
        raise UnsafeCode(f"Code bhul (syntax): {e.msg}") from e
    for node in ast.walk(tree):
        if not isinstance(node, _ALLOWED_NODES):
            raise UnsafeCode(f"Ei code allowed nuhen: {type(node).__name__}")
        if isinstance(node, ast.Name) and node.id not in _ALLOWED_NAMES:
            raise UnsafeCode(f"Unknown name: {node.id}")
        if isinstance(node, ast.Attribute):
            a = node.attr
            if a.startswith("_") or a in _BLOCKED_ATTRS or a.startswith("to_") and a not in {"to_frame", "to_list", "to_dict", "to_period", "to_timestamp"} or a.startswith("read_"):
                raise UnsafeCode(f"Ei kaama allowed nuhen: .{a}")
            if isinstance(node.value, ast.Name) and node.value.id == "pd" and a not in _PD_FUNCS:
                raise UnsafeCode(f"pd.{a} allowed nuhen")
    return tree


def run(code: str, df: pd.DataFrame):
    tree = check(code)
    return eval(compile(tree, "<ai-code>", "eval"), {"__builtins__": {}}, {"df": df.copy(), "pd": pd})


def to_frame(result) -> pd.DataFrame:
    """Turn any result (number, Series, DataFrame) into a table for display."""
    if isinstance(result, pd.DataFrame):
        return result.reset_index() if not isinstance(result.index, pd.RangeIndex) else result
    if isinstance(result, pd.Series):
        name = result.name if result.name is not None else "value"
        return result.to_frame(name=str(name)).reset_index()
    return pd.DataFrame({"answer": [result]})
