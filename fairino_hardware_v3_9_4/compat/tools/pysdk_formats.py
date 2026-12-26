#!/usr/bin/env python3
"""Static XML-RPC request formats of the Fairino Python SDK, compared with the C++ SDK.

The Python SDK (fairino 2.2.1, plain xmlrpc.client) is known to work with the
real controller. Its method bodies coerce arguments before sending, e.g.
`acc = float(acc)` / `joint_pos = list(map(float, joint_pos))` /
`self.robot.ServoJ(joint_pos, axisPos, acc, ...)`. This tool reads Robot.py
with `ast` (nothing is imported or run), infers the XML-RPC type of each
argument of every `self.robot.<Method>(...)` call and, with --calls, compares
against the requests the C++ SDK sent to the fake controller (calls.jsonl).

    pysdk_formats.py Robot.py --out data/pysdk_formats.json \
        --calls data/offline/calls.jsonl --md data/pysdk_vs_cpp.md

Type codes: i int, d double, s string, b bool, A array, A[n:d] array of n doubles,
? unknown (not coerced in the method body).
"""
import argparse
import ast
import json
import re
from collections import defaultdict


def lit_code(v):
    if isinstance(v, bool):
        return "b"
    if isinstance(v, int):
        return "i"
    if isinstance(v, float):
        return "d"
    if isinstance(v, str):
        return "s"
    return "?"


def expr_code(e, env):
    """Type code of an expression, using the local coercions in env."""
    if isinstance(e, ast.Constant):
        return lit_code(e.value)
    if isinstance(e, ast.UnaryOp) and isinstance(e.operand, ast.Constant):
        return lit_code(e.operand.value)
    if isinstance(e, ast.Name):
        return env.get(e.id, "?")
    if isinstance(e, ast.Call) and isinstance(e.func, ast.Name):
        f = e.func.id
        if f in ("float",):
            return "d"
        if f in ("int", "len"):
            return "i"
        if f == "str":
            return "s"
        if f == "bool":
            return "b"
        if f == "list" and e.args:
            a = e.args[0]
            if (isinstance(a, ast.Call) and isinstance(a.func, ast.Name) and a.func.id == "map"
                    and a.args and isinstance(a.args[0], ast.Name)):
                inner = {"float": "d", "int": "i", "str": "s"}.get(a.args[0].id, "?")
                return f"A[{inner}]"
            return "A"
    if isinstance(e, (ast.List, ast.Tuple)):
        inner = {expr_code(x, env) for x in e.elts}
        return f"A[{len(e.elts)}:{inner.pop()}]" if len(inner) == 1 else "A"
    if isinstance(e, ast.ListComp):
        return "A"
    if isinstance(e, ast.BinOp):
        l, r = expr_code(e.left, env), expr_code(e.right, env)
        if "d" in (l, r):
            return "d"
        if l == r:
            return l
    return "?"


def method_calls(fn):
    """[(xmlrpc_method, [codes])] for every self.robot.X(...) call in fn."""
    env = {}
    out = []

    class V(ast.NodeVisitor):
        def visit_Assign(self, node):
            self.generic_visit(node)
            for t in node.targets:
                if isinstance(t, ast.Name):
                    c = expr_code(node.value, env)
                    if c != "?" or t.id not in env:
                        env[t.id] = c

        def visit_Call(self, node):
            self.generic_visit(node)
            f = node.func
            if (isinstance(f, ast.Attribute) and isinstance(f.value, ast.Attribute)
                    and f.value.attr == "robot" and isinstance(f.value.value, ast.Name)
                    and f.value.value.id == "self"):
                out.append((f.attr, [expr_code(a, env) for a in node.args]))

    V().visit(fn)
    return out


def cpp_code(t):
    t = str(t)
    if t in ("i4", "int"):
        return "i"
    if t == "double":
        return "d"
    if t == "string":
        return "s"
    if t == "boolean":
        return "b"
    m = re.match(r"array\[(\d+) (\w+)\]", t)
    if m:
        return f"A[{m.group(1)}:{cpp_code(m.group(2))}]"
    if t.startswith("array"):
        return "A"
    return t


def compatible(py, cpp):
    if py == "?" or py == cpp:
        return True
    if py.startswith("A") and cpp.startswith("A"):
        pi = re.match(r"A\[(?:(\d+):)?(\w|\?)\]", py)
        ci = re.match(r"A\[(\d+):(\w)\]", cpp)
        if not pi or not ci:
            return True
        n_ok = pi.group(1) is None or pi.group(1) == ci.group(1)
        t_ok = pi.group(2) in ("?", ci.group(2))
        return n_ok and t_ok
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("robot_py")
    ap.add_argument("--out", required=True)
    ap.add_argument("--calls", help="fake-controller log of the C++ SDK (calls.jsonl)")
    ap.add_argument("--md")
    a = ap.parse_args()

    tree = ast.parse(open(a.robot_py, encoding="utf-8").read())
    py = defaultdict(set)
    for cls in tree.body:
        if isinstance(cls, ast.ClassDef):
            for fn in cls.body:
                if isinstance(fn, ast.FunctionDef):
                    for m, codes in method_calls(fn):
                        py[m].add(" ".join(codes))
    json.dump({m: sorted(v) for m, v in sorted(py.items())}, open(a.out, "w"), indent=1)
    print(f"python SDK: {len(py)} XML-RPC methods")
    if not a.calls:
        return

    cpp = defaultdict(set)
    for line in open(a.calls):
        r = json.loads(line)
        if r.get("ev") == "xmlrpc":
            cpp[r["method"]].add(" ".join(cpp_code(t) for t in r["types"]))

    rows = []
    for m in sorted(cpp):
        cformats = sorted(cpp[m])
        if m not in py:
            rows.append((m, "NOT-IN-PY", cformats, []))
            continue
        pformats = sorted(py[m])
        ok = any(
            len(p.split()) == len(c.split())
            and all(compatible(x, y) for x, y in zip(p.split(), c.split()))
            for c in cformats for p in pformats)
        rows.append((m, "match" if ok else "DIFF", cformats, pformats))
    counts = defaultdict(int)
    for r in rows:
        counts[r[1]] += 1
    print(dict(counts))
    if a.md:
        with open(a.md, "w") as f:
            f.write("# C++ SDK 2.3.4 requests vs Python SDK 2.2.1 (static)\n\n")
            f.write(f"Summary: {dict(counts)}\n\n| method | verdict | C++ sent | Python sends |\n|---|---|---|---|\n")
            for m, v, c, p in sorted(rows, key=lambda r: (r[1] == "match", r[0])):
                f.write(f"| {m} | {v} | {'<br>'.join(c)} | {'<br>'.join(p)} |\n")
    for m, v, c, p in rows:
        if v != "match":
            print(f"{v:10s} {m}\n   cpp: {c}\n   py : {p}")


if __name__ == "__main__":
    main()
