#!/usr/bin/env python3
"""Join runner results with the XML-RPC calls logged between their markers and
compare what the SDK sends with the controller's parameter formats.

    analyze.py --results results.jsonl --calls calls.jsonl \
               --formats sim_formats.json [--formats real_formats.json] --md matrix.md
"""
import argparse
import json
import re

CODE = {"i4": "i", "int": "i", "double": "d", "string": "s", "boolean": "b", "struct": "S"}


def wire_fmt(types):
    """['i4','array[6 double]'] -> ['i','A']  (xmlrpc-c 'A' = any array)."""
    out = []
    for t in types:
        out.append("A" if t.startswith("array") else CODE.get(t, t))
    return out


def compare(sent, fmt):
    if fmt is None:
        return "?"
    if len(sent) != len(fmt):
        return f"COUNT {len(sent)}≠{len(fmt)}"
    bad = [i for i, (a, b) in enumerate(zip(sent, fmt)) if not (a == b or (b.startswith("(") and a == "A"))]
    return "ok" if not bad else "TYPE " + ",".join(f"#{i}:{sent[i]}≠{fmt[i]}" for i in bad)


def load_formats(paths, method_lists):
    """method_lists: {target: set(listMethods)} to tell 'not on controller' from 'not probed'."""
    res = []
    for p in paths or []:
        d = json.load(open(p))
        t = d.get("target", p)
        methods = dict(d["methods"])
        for m in method_lists.get(t, ()):
            methods.setdefault(m, {"unprobed": True})
        res.append((t, methods, bool(method_lists.get(t))))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True)
    ap.add_argument("--calls", required=True)
    ap.add_argument("--formats", action="append")
    ap.add_argument("--method-list", action="append", default=[],
                    help="target=path to a system.listMethods dump, e.g. 192.168.50.2=sim_methods.txt")
    ap.add_argument("--md")
    ap.add_argument("--json")
    a = ap.parse_args()
    calls = [json.loads(l) for l in open(a.calls)]
    results = [json.loads(l) for l in open(a.results)]
    lists = {}
    for item in a.method_list:
        t, path = item.split("=", 1)
        lists[t] = {l.strip() for l in open(path) if l.strip()}
    fmts = load_formats(a.formats, lists)

    # group xmlrpc calls by marker
    groups, cur = {}, None
    seq = []
    for c in calls:
        if c.get("ev") == "marker":
            m = re.match(r"BEGIN (\w+)\((.*)\)$", c["text"], re.S)
            if m:
                cur = (m.group(1), m.group(2))
                seq.append(cur)
                groups.setdefault(len(seq) - 1, [])
            elif c["text"].startswith("END"):
                cur = None
        elif c.get("ev") == "xmlrpc" and cur is not None:
            groups[len(seq) - 1].append(c)

    rows = []
    run_results = [r for r in results if "result" in r]
    for i, r in enumerate(run_results):
        xs = groups.get(i, [])
        sdk = []
        for x in xs:
            sent = wire_fmt(x.get("types", []))
            cmp_ = {}
            for name, methods, has_list in fmts:
                v = methods.get(x["method"])
                if v is None:
                    cmp_[name] = "NOT-ON-CONTROLLER" if has_list else "MISSING"
                elif v.get("unprobed"):
                    cmp_[name] = "unprobed"
                elif "skipped" in v:
                    cmp_[name] = "skipped"
                elif v.get("n") is None:
                    cmp_[name] = "n/a"
                else:
                    f = v.get("fmt", [])
                    cmp_[name] = compare(sent, f) if len(f) == v["n"] else f"partial({v['n']})"
            sdk.append(dict(method=x["method"], sent="".join(sent), params=x.get("params"), cmp=cmp_))
        rows.append(dict(cmd=r["cmd"], args=r["args"], cat=r["cat"], result=r.get("result"),
                         server=r.get("server"), calls=sdk))

    if a.json:
        json.dump(rows, open(a.json, "w"), indent=1)
    if a.md:
        names = [n for n, _, _ in fmts]
        with open(a.md, "w") as f:
            f.write("| ROS command | cat | reply | server | XML-RPC method (sent) | " +
                    " | ".join(names) + " |\n|" + "---|" * (5 + len(names)) + "\n")
            for r in rows:
                cs = r["calls"] or [dict(method="—", sent="", cmp={n: "" for n in names})]
                for j, c in enumerate(cs):
                    head = (f"| `{r['cmd']}({r['args'][:24]})` | {r['cat']} | `{str(r['result'])[:30]}` | "
                            f"{r['server']} |") if j == 0 else "| | | | |"
                    f.write(f"{head} {c['method']} ({c['sent']}) | " +
                            " | ".join(c["cmp"].get(n, "") for n in names) + " |\n")
    # summary to stdout
    from collections import Counter
    cnt = Counter()
    for r in rows:
        if not r["calls"]:
            cnt["no xmlrpc call"] += 1
        for c in r["calls"]:
            for n, v in c["cmp"].items():
                cnt[(n, v.split()[0] if v else v)] += 1
        if r["server"] and r["server"] != "alive":
            cnt["server " + r["server"]] += 1
    for k, v in sorted(cnt.items(), key=str):
        print(k, v)


if __name__ == "__main__":
    main()
