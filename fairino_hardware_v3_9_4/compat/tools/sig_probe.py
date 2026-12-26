#!/usr/bin/env python3
"""Recover the XML-RPC parameter format of controller methods without running them.

The controller decodes parameters with xmlrpc-c format strings and returns
fault -502 (wrong item count) or -501 (wrong type) *before* running the method.
For each method:
  1. send 200 base64 items -> "requests exactly N items" gives N
  2. for item i: send correct dummies for items < i and base64 from i on;
     the -501 fault names the type expected at i.
Every request contains at least one base64 item that no specifier accepts, so
no request is ever valid and nothing is executed.

WARNING: zero-parameter methods ignore their arguments and RUN (seen on the
simulator), and the 2026-12-17 full run on the simulator was followed by its
controller process going down. Use --methods with a reviewed list, not a full
sweep, and never sweep a real robot.

Methods whose format ends in '*' (accepting extra items) can't be counted this
way. They are reported as such and never sent a guessed "complete" call.

    sig_probe.py --target 192.168.50.2 --out sim_formats.json
    sig_probe.py --target 192.168.58.2 --out real_formats.json --only-from sim_formats.json
"""
import argparse
import json
import re
import socket
import sys
import time
import xmlrpc.client

# Never sent anything, not even an invalid call.
BLOCK = re.compile(
    r"^(system\.|ShutDown|SoftwareUpgrade|KernelUpgrade|JointAllParamUpgrade|SetEncoderUpgrade|"
    r"SetSysServoBootMode|SetRobotType|SetSSH|GetSSH|FileDelete|SlaveFileWrite|RobotMCULogCollect|"
    r"SetAxleFileType|sleep_ms|WaitMs|LoadDefaultProgConfig|.*Upgrade.*)")

B = xmlrpc.client.Binary(b"\x00")
TYPE_DUMMY = {"INT": 0, "I4": 0, "DOUBLE": 0.0, "STRING": "", "BOOLEAN": False, "BOOL": False,
              "ARRAY": [], "STRUCT": {}}
TYPE_CODE = {"INT": "i", "I4": "i", "DOUBLE": "d", "STRING": "s", "BOOLEAN": "b", "BOOL": "b",
             "ARRAY": "A", "STRUCT": "S"}


class Probe:
    def __init__(self, target, rate):
        self.p = xmlrpc.client.ServerProxy(f"http://{target}:20003/RPC2")
        self.gap = 1.0 / rate
        self.calls = 0

    def call(self, method, args):
        time.sleep(self.gap)
        self.calls += 1
        try:
            r = getattr(self.p, method)(*args)
            return ("EXECUTED", r)
        except xmlrpc.client.Fault as f:
            return (f.faultCode, f.faultString)

    def count(self, method):
        code, msg = self.call(method, [B] * 200)
        m = re.search(r"requests exactly (\d+) items", str(msg))
        if m:
            return int(m.group(1)), None
        return None, (code, str(msg)[:200])

    def types(self, method, n):
        fmt, dummies = [], []
        for i in range(n):
            code, msg = self.call(method, dummies + [B] * (n - i))
            msg = str(msg)
            m = (re.search(r"where type (\w+) was expected", msg)
                 or re.search(r"where (\w+) type was expected", msg)
                 or re.search(r"specifier requires type (\w+)", msg))
            if code == "EXECUTED" or not m:
                return fmt, f"item {i}: {code} {msg[:160]}"
            t = m.group(1).upper()
            spec = re.search(r"the '(.)' specifier", msg)
            if t == "ARRAY" and spec and spec.group(1) == "(":
                inner, note = self.inner_array(method, dummies, n - i - 1)
                if note:
                    return fmt + ["(?)"], note
                fmt.append("(" + "".join(TYPE_CODE[x] for x in inner) + ")")
                dummies.append([TYPE_DUMMY[x] for x in inner])
                continue
            fmt.append(TYPE_CODE.get(t, t))
            dummies.append(TYPE_DUMMY.get(t, 0))
        return fmt, None

    def inner_array(self, method, prefix, rest):
        code, msg = self.call(method, prefix + [[]] + [B] * rest)
        m = re.search(r"requests (?:exactly )?(\d+) items from array, but array has only 0", str(msg))
        if not m:
            return None, f"inner array: {str(msg)[:160]}"
        k, inner, items = int(m.group(1)), [], []
        for j in range(k):
            code, msg = self.call(method, prefix + [items + [B] * (k - j)] + [B] * rest)
            mm = (re.search(r"where type (\w+) was expected", str(msg))
                  or re.search(r"where (\w+) type was expected", str(msg)))
            if not mm:
                return None, f"inner item {j}: {str(msg)[:160]}"
            t = mm.group(1).upper()
            inner.append(t)
            items.append(TYPE_DUMMY.get(t, 0))
        return inner, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--rate", type=float, default=10.0, help="max requests per second")
    ap.add_argument("--only-from", help="probe only methods with an exact count in this result file")
    ap.add_argument("--methods", help="comma-separated subset")
    ap.add_argument("--all-methods", action="store_true",
                    help="sweep every listed method (simulator only; see WARNING)")
    a = ap.parse_args()
    if not (a.methods or a.only_from or a.all_methods):
        ap.error("give --methods, --only-from or --all-methods")
    socket.setdefaulttimeout(5)
    pr = Probe(a.target, a.rate)
    methods = sorted(pr.p.system.listMethods())
    if a.only_from:
        ref = json.load(open(a.only_from))["methods"]
        # n >= 1 only: a zero-parameter method that ignores its arguments would run
        allowed = {m for m, v in ref.items() if (v.get("n") or 0) >= 1}
        methods = [m for m in methods if m in allowed]
    if a.methods:
        sel = set(a.methods.split(","))
        methods = [m for m in methods if m in sel]
    out = {"target": a.target, "time": time.strftime("%Y-%m-%dT%H:%M:%S"), "methods": {}}
    for idx, m in enumerate(methods):
        if BLOCK.match(m):
            out["methods"][m] = {"skipped": "blocklist"}
            continue
        try:
            n, why = pr.count(m)
            rec = {"n": n}
            if n is None:
                rec["note"] = why
            elif n:
                fmt, note = pr.types(m, n)
                rec["fmt"] = fmt
                if note:
                    rec["note"] = note
        except (OSError, ConnectionError) as e:
            print(f"connection error at {m}: {e}; stopping", file=sys.stderr)
            out["aborted"] = f"{m}: {e}"
            break
        out["methods"][m] = rec
        if idx % 25 == 0:
            print(f"{idx}/{len(methods)} {m} {rec}", file=sys.stderr, flush=True)
    out["calls"] = pr.calls
    json.dump(out, open(a.out, "w"), indent=1, sort_keys=True)
    print(f"done: {len(out['methods'])} methods, {pr.calls} calls", file=sys.stderr)


if __name__ == "__main__":
    main()
